#!/usr/bin/env python3
"""Score SW_Pharmacist outputs (contract B) for patient readability and contract rules (Person 3).

Per run directory (one contract B JSON per prescription):
  - items       = every purpose / how_to_take / side effect / warning string of found drugs
  - too long    = item over 20 words (prompt rule 3)
  - jargon      = item containing a clinical term from JARGON (a patient would not understand it)
  - for doctors = item addressed to clinicians ("instruct patients", "monitor ...", "administer")
  - how_to_take without "as your doctor wrote" (prompt rule 2)
  - schedule    = how_to_take that states how often / when to take it (prompt rule 2: only the doctor's
                  schedule counts; seen: metformin prescribed twice a day, label text "once daily with
                  the evening meal")
  - found       = drugs with found_in_db true / drugs in the corpus
All versions are scored with the same lists, so numbers are comparable.
Usage: python eval/pharmacist/score_pharmacist.py eval/pharmacist/runs/v1 [more run dirs]
"""
import json
import re
import sys
from pathlib import Path

JARGON = (r"\b(indicated|susceptible|microorganisms?|adjunctive|mortality|myocardial|renal|hepat\w*|anaphylact\w*|"
          r"hypotension|hyperkalemia|gastrointestinal|dysmenorrhea|angioedema|therapy|fetus|fetal|intolerance|"
          r"administ\w*|discontinu\w*|concomitant|contraindicat\w*|hypersensitivity|mucosal|pharmacokinetic\w*|"
          r"efficacy|antibacterial|osteoarthritis|rheumatoid|nasopharyngitis|arthralgia|extremit\w*|myalgia|"
          r"dyspepsia|pruritus|edema|lipoprotein|pediatric|jaundice|radiological)\b")
SCHEDULE = (r"\b(once|twice|three times|four times|daily|every \d+ hours|at bedtime|in the morning|"
            r"in the evening|at night|evening meal|morning meal)\b")
FOR_DOCTORS = r"\binstruct\b|\bpatients\b|\bmonitor\b|\badminister\b|\bphysician\b|\bprescriber\b|\bclinician"


def items(drug):
    return [drug["purpose"], drug["how_to_take"], *drug["common_side_effects"], *drug["warnings"]]


def score(run_dir):
    s = {"docs": 0, "drugs": 0, "found": 0, "items": 0, "too_long": 0, "jargon": 0, "for_doctors": 0,
         "no_doctor_line": 0, "schedule": 0}
    examples = []
    for f in sorted(Path(run_dir).glob("*.json")):
        s["docs"] += 1
        for d in json.loads(f.read_text(encoding="utf-8"))["drugs"]:
            s["drugs"] += 1
            if not d["found_in_db"]:
                continue
            s["found"] += 1
            if not d["how_to_take"].rstrip(". ").lower().endswith("as your doctor wrote"):
                s["no_doctor_line"] += 1
            if re.search(SCHEDULE, d["how_to_take"], re.I):
                s["schedule"] += 1
                examples.append(f"{f.stem} {d['generic']}: [schedule] {d['how_to_take'][:120]}")
            for t in filter(None, items(d)):
                s["items"] += 1
                bad = []
                if len(t.split()) > 20:
                    s["too_long"] += 1
                    bad.append("long")
                if re.search(JARGON, t, re.I):
                    s["jargon"] += 1
                    bad.append("jargon")
                if re.search(FOR_DOCTORS, t, re.I):
                    s["for_doctors"] += 1
                    bad.append("for doctors")
                if bad and len(examples) < 6:
                    examples.append(f"{f.stem} {d['generic']}: [{', '.join(bad)}] {t[:110]}")
    return s, examples


for run in sys.argv[1:]:
    s, ex = score(run)
    n = s["items"] or 1
    print(f"\n== {run}: {s['docs']} prescription(s), {s['found']}/{s['drugs']} drugs found, {s['items']} items")
    print(f"   too long (>20 words)   {s['too_long']:3}  ({s['too_long'] / n:.0%})")
    print(f"   clinical jargon        {s['jargon']:3}  ({s['jargon'] / n:.0%})")
    print(f"   addressed to doctors   {s['for_doctors']:3}  ({s['for_doctors'] / n:.0%})")
    print(f"   how_to_take missing 'as your doctor wrote': {s['no_doctor_line']}/{s['found']}")
    print(f"   how_to_take states a schedule (forbidden):  {s['schedule']}/{s['found']}")
    for e in ex[:6]:
        print("   e.g.", e)
