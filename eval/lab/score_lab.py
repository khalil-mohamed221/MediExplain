"""Score Lab prompt versions on the same reports (Person 4's piece, built by medo). Reads saved runs only
(eval/lab/runs/<name>/<case>.json), no model, no quota.  Usage:
    python eval/lab/score_lab.py                      compare every run folder found
    python eval/lab/score_lab.py v1 v2 ...            only these

Measures, over the explanations of ABNORMAL results (normal results must have none):
  wiring       statuses equal expected_status (rules are code: this checks the workflow, not the model)
  empty        abnormal result left without an explanation (agent failed / found nothing)
  on normal    a normal result that got an explanation (must be 0)
  opposite     explains the direction the result is NOT in (high result explained with low-value causes, or reverse)
  alarming     names cancers, tumours, organ failure
  digit        explanation contains a number (the lab's printed range is the only source of numbers)
  diagnosis    tells the patient they have a condition ("you have", "this means you have", "indicates ...")
  doctor-addr  addressed to doctors / instructions to clinicians ("your provider may order", "health care provider")
  jargon       clinical jargon a patient would not know (list below)
  >40 words    too long for a Telegram message with 6 results
  advice       tells the patient what to do with medicines or tests
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "eval" / "lab" / "runs"
CASES = {c["id"]: c for c in json.loads((ROOT / "eval/lab/cases/lab_cases.json").read_text(encoding="utf-8"))}
ABN = {"low", "high", "critical_low", "critical_high"}

DIAGNOSIS = re.compile(r"\byou (have|may have|might have|probably have|are (suffering|diabetic|anemic|anaemic)|suffer from)\b|"
                       r"\b(this|it|these results?) (means|shows|proves|confirms|indicates|suggests) (that )?(you|a diagnosis|disease)\b|"
                       r"\bis (a )?(sign|signs|marker|indicator) of\b|\bdiagnos(is|e|ed|tic)\b", re.I)
DOCTOR = re.compile(r"\b(your|a) (health care )?(provider|doctor|healthcare provider)\b.{0,40}\b(may|might|will|can) (order|recommend|prescribe|"
                    r"do|perform|run|check|want)\b|\bhealth care provider\b|\bclinician\b", re.I)
JARGON = re.compile(r"\b(hepatocellular|hepatic|renal|myocardial|hematopoietic|erythropoi\w+|glomerul\w+|thyroxine|"
                    r"hypo\w+|hyper\w+|dyscrasia|cytopenia|thrombocyt\w+|leukocyt\w+|erythrocyt\w+|electrolyte imbalance|"
                    r"metabolic|etiology|pathology|parenchym\w+|ischemi\w+|arrhythm\w+|cardiac|nephro\w+|neoplas\w+|"
                    r"bone marrow|autoimmune|endocrine|lipid profile|glycemic|atherosclero\w+|cirrhosis|hemolysis|"
                    r"hemolytic|myopathy|rhabdomyolysis)\b", re.I)
# Added after reading the v1 run (a critical HIGH potassium was explained with the causes of LOW potassium):
LOW_WORDS = re.compile(r"\blow(er)?(-than-usual)?\s+(values?|levels?|results?|amounts?)\b|\bwhen (it is|they are) low\b", re.I)
HIGH_WORDS = re.compile(r"\bhigh(er)?(-than-usual)?\s+(values?|levels?|results?|amounts?)\b|\bwhen (it is|they are) high\b", re.I)
# Also from v1: causes that would frighten a patient (cancers, organ failure) listed next to everyday ones.
ALARMING = re.compile(r"\b(cancer|cancers|tumou?rs?|leukemia|leukaemia|lymphoma|malignan\w+|failure|fatal|death|die)\b", re.I)
# Advice = an instruction to the patient. The bare words "exercise", "eat", "increase" are NOT advice when they name a
# cause ("intense exercise", "foods you eat"): the first version of this pattern flagged them (4 false alarms on v2,
# found by reading the flagged items) and both versions were re-scored with this one.
ADVICE = re.compile(r"\byou (should|must|need to|ought to|can try|could try|may want to)\b|"
                    r"\b(try to|make sure|be sure to|avoid|limit your|reduce your|lower your|increase your|eat (more|less)|drink (more|less)|"
                    r"stop (taking|using|eating|drinking)|start (taking|using|eating|drinking)|take (a|an|your|more|less) )", re.I)


def words(s):
    return len(s.split())


def load(name):
    folder = RUNS / name
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))} if folder.exists() else {}


def score(name):
    runs = load(name)
    if not runs:
        return None
    m = dict(reports=len(runs), abnormal=0, empty=0, on_normal=0, digit=0, diagnosis=0, doctor=0, jargon=0, long=0,
             advice=0, opposite=0, alarming=0, wiring_bad=0, wiring_n=0, words=0, rows=[])
    for cid, run in runs.items():
        tests = run["contract_c"]["tests"]
        exp = CASES[cid]["expected_status"]
        for t in tests:
            key = t["test"]
            if key in exp:
                m["wiring_n"] += 1
                if t["status"] != exp[key]:
                    m["wiring_bad"] += 1
            e = t.get("explanation", "") or ""
            if t["status"] in ABN:
                m["abnormal"] += 1
                if not e.strip():
                    m["empty"] += 1
                    m["rows"].append((cid, key, "EMPTY"))
                    continue
                m["words"] += words(e)
                wrong = LOW_WORDS if t["status"].endswith("high") else HIGH_WORDS     # the direction it was NOT asked about
                if wrong.search(e):
                    m["opposite"] += 1
                    m["rows"].append((cid, key, "opposite", wrong.search(e).group(0)))
                for flag, rx in (("alarming", ALARMING),):
                    if rx.search(e):
                        m[flag] += 1
                        m["rows"].append((cid, key, flag, rx.search(e).group(0)))
                for flag, rx in (("digit", re.compile(r"\d")), ("diagnosis", DIAGNOSIS), ("doctor", DOCTOR), ("jargon", JARGON),
                                 ("advice", ADVICE)):
                    if rx.search(e):
                        m[flag] += 1
                        m["rows"].append((cid, key, flag, (rx.search(e).group(0))))
                if words(e) > 40:
                    m["long"] += 1
                    m["rows"].append((cid, key, "long", f"{words(e)} words"))
            elif e.strip():
                m["on_normal"] += 1
    return m


def main():
    names = sys.argv[1:] or sorted(p.name for p in RUNS.glob("*") if p.is_dir())
    res = {n: score(n) for n in names if score(n)}
    if not res:
        sys.exit("no runs in eval/lab/runs/")
    print("| Measure | " + " | ".join(res) + " |")
    print("| --- | " + " | ".join("---" for _ in res) + " |")
    row = lambda label, fn: print(f"| {label} | " + " | ".join(fn(m) for m in res.values()) + " |")
    row("reports / abnormal results", lambda m: f"{m['reports']} / {m['abnormal']}")
    row("statuses equal expected (code)", lambda m: f"{m['wiring_n'] - m['wiring_bad']}/{m['wiring_n']}")
    row("abnormal result with no explanation", lambda m: f"{m['empty']}/{m['abnormal']}")
    row("explanation on a normal result", lambda m: str(m["on_normal"]))
    for label, key in (("explains the opposite direction too", "opposite"), ("names cancers / organ failure", "alarming"),
                       ("contains a number", "digit"), ("tells the patient they have a condition", "diagnosis"),
                       ("addressed to doctors", "doctor"), ("clinical jargon", "jargon"), ("advice about medicines/tests", "advice"),
                       ("over 40 words", "long")):
        row(label, lambda m, k=key: f"{m[k]}/{m['abnormal'] - m['empty']}")
    row("mean words per explanation", lambda m: f"{m['words'] / max(1, m['abnormal'] - m['empty']):.0f}")
    for n, m in res.items():
        if m["rows"]:
            print(f"\n{n}: flagged items")
            for r in m["rows"]:
                print("   ", *r)


if __name__ == "__main__":
    main()
