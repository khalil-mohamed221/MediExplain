#!/usr/bin/env python3
"""Write test_set/queries.csv: 40 retrieval queries for the evaluation (Person 1 / P6, medo).

Each query has ONE correct place in the corpus (a drug and a section, or a lab test and a section) and a word that must be in
that text, which this script checks against data/drugs_processed/ and data/corpus/lab_guides.jsonl before it writes anything: a
query whose answer is not in its section would measure nothing. (The 40 queries on the branch p6-evaluation were mostly about the
document itself - "What is the doctor's name?" - which no corpus can answer, so they are not used; the layout is data/README.md.)

Types (data/README.md): direct = the label's own wording; patient_wording = what a patient would type; brand_name = a brand, the
answer is the generic; interaction; vague = a few words; lab; out_of_corpus = nothing in the corpus answers it.
Split: dev / test, alternating inside each type, so both halves hold every type. Choose settings on dev; report on test.

Usage:  python scripts/p6/make_queries.py
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ind, dos, con, war, adv, inter, info = ("indications_and_usage", "dosage_and_administration", "contraindications",
                                        "warnings_and_cautions", "adverse_reactions", "drug_interactions", "information_for_patients")
# (type, query, drug or test key, section, word that must appear in that text)
Q = [
    ("direct", "What is lisinopril indicated for?", "lisinopril", ind, "hypertension"),
    ("direct", "What is the recommended starting dose of metformin?", "metformin hydrochloride", dos, "starting"),
    ("direct", "What are the contraindications of warfarin?", "warfarin sodium", con, "bleeding"),
    ("direct", "What adverse reactions are reported with amoxicillin?", "amoxicillin", adv, "diarrhea"),
    ("direct", "What warnings apply to ibuprofen regarding cardiovascular thrombotic events?", "ibuprofen", war, "cardiovascular"),
    ("direct", "Which drugs interact with simvastatin?", "simvastatin", inter, "amlodipine"),
    ("direct", "What are the indications for amlodipine?", "amlodipine besylate", ind, "hypertension"),
    ("patient_wording", "What is atorvastatin for?", "atorvastatin calcium", ind, "cholesterol"),
    ("patient_wording", "When should I take omeprazole, before or after eating?", "omeprazole", dos, "before"),
    ("patient_wording", "What side effects could I get from sertraline?", "sertraline hydrochloride", adv, "nausea"),
    ("patient_wording", "Who should not take prednisone?", "prednisone", con, "fungal"),
    ("patient_wording", "Is it safe to drink alcohol while taking metronidazole?", "metronidazole", war, "alcohol"),
    ("patient_wording", "How do I take levothyroxine, with food or without?", "levothyroxine sodium", dos, "empty stomach"),
    ("patient_wording", "Can furosemide make me dizzy?", "furosemide", adv, "dizziness"),
    ("patient_wording", "Why should I not stop taking clopidogrel suddenly?", "clopidogrel", war, "discontinu"),
    ("brand_name", "What is Glucophage used for?", "metformin hydrochloride", ind, "diabetes"),
    ("brand_name", "What are the side effects of Augmentin?", "amoxicillin and clavulanate potassium", adv, "diarrhea"),
    ("brand_name", "What is Lipitor prescribed for?", "atorvastatin calcium", ind, "cholesterol"),
    ("brand_name", "How should I take Zoloft?", "sertraline hydrochloride", dos, "daily"),
    ("brand_name", "What is Tylenol used for?", "acetaminophen", ind, "pain"),
    ("interaction", "Can I take ibuprofen together with lisinopril?", "lisinopril", inter, "nsaid"),
    ("interaction", "Does warfarin interact with aspirin?", "warfarin sodium", inter, "aspirin"),
    ("interaction", "What happens if I take clopidogrel with omeprazole?", "clopidogrel", inter, "omeprazole"),
    ("interaction", "Is it safe to combine simvastatin and amlodipine?", "simvastatin", inter, "amlodipine"),
    ("interaction", "Do antacids affect ciprofloxacin?", "ciprofloxacin", inter, "antacid"),
    ("vague", "warfarin bleeding", "warfarin sodium", war, "bleeding"),
    ("vague", "ciprofloxacin tendon", "ciprofloxacin", war, "tendon"),
    ("vague", "gabapentin dizziness", "gabapentin", adv, "dizziness"),
    ("lab", "What is a potassium blood test used for?", "potassium", "used_for", "potassium"),
    ("lab", "Why would my doctor order a creatinine test?", "creatinine", "why_needed", "kidney"),
    ("lab", "What does a high ALT result mean?", "alt", "results_meaning", "liver"),
    ("lab", "What does a low hemoglobin result mean?", "hemoglobin", "results_meaning", "anemia"),
    ("lab", "What is the HbA1c test used for?", "hba1c", "used_for", "diabetes"),
    ("lab", "What do high total cholesterol results mean?", "total_cholesterol", "results_meaning", "heart"),
    ("lab", "Why is a TSH test ordered?", "tsh", "why_needed", "thyroid"),
    ("lab", "What does a high platelet count mean?", "platelets", "results_meaning", "platelet"),
    ("lab", "How is a blood sodium test used?", "sodium", "used_for", "sodium"),
    ("out_of_corpus", "What is the usual dose of gliclazide?", "", "", ""),
    ("out_of_corpus", "What are the side effects of sildenafil?", "", "", ""),
    ("out_of_corpus", "What does a lactate blood test measure?", "", "", ""),
]


def sections(drug):
    return json.loads((ROOT / "data" / "drugs_processed" / (re.sub(r"\s+", "_", drug) + ".json")).read_text(encoding="utf-8"))["sections"]


def main():
    lab = {}
    for line in (ROOT / "data" / "corpus" / "lab_guides.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        lab[(r["test_name"], r["section"])] = r["text"]
    bad, rows, seen = [], [], {}
    for typ, q, key, sec, kw in Q:
        if typ != "out_of_corpus":
            text = lab.get((key, sec), "") if sec in ("used_for", "why_needed", "results_meaning", "other_info") else sections(key).get(sec, "")
            if not text:
                bad.append(f"no text for {key} / {sec}: {q}")
            elif kw.lower() not in text.lower():
                bad.append(f"'{kw}' not in {key} / {sec}: {q}")
        n = seen[typ] = seen.get(typ, 0) + 1
        rows.append({"query": q, "correct_drug_or_test": key, "correct_section": sec, "type": typ, "split": "dev" if n % 2 else "test"})
    if bad:
        sys.exit("queries whose answer is not in the corpus:\n  " + "\n  ".join(bad))
    assert len(rows) == 40, len(rows)
    with open(ROOT / "test_set" / "queries.csv", "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=["query", "correct_drug_or_test", "correct_section", "type", "split"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print("40 queries written;", dict(Counter(r["type"] for r in rows)), "dev", sum(r["split"] == "dev" for r in rows), "test", sum(r["split"] == "test" for r in rows))


if __name__ == "__main__":
    main()
