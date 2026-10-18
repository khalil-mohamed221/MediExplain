"""Write eval/lab/cases/lab_cases.json: the lab reports the Lab prompt versions are compared on (Person 4's piece,
built by medo). Case L1 is the real LAB-001 ground truth (test_set/ground_truth/LAB-001.json); the others are
hand-made contract-A test lists chosen to cover other test groups (blood count, iron, thyroid), SI units
(mmol/L, umol/L), critical lows and an all-normal report. `expected_status` is what the rules code must answer
(checked end to end, so a wiring mistake in SW_Lab shows up); explanations are scored by score_lab.py.

Usage: python eval/lab/make_cases.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def t(name, value, unit, lo, hi, flag=None):
    return {"name": name, "value": value, "unit": unit, "ref_low": lo, "ref_high": hi, "printed_flag": flag, "confidence": 1.0}


gt = json.loads((ROOT / "test_set" / "ground_truth" / "LAB-001.json").read_text(encoding="utf-8"))
cases = [
    {"id": "L1-LAB-001", "note": "real ground truth: critical potassium + 5 high", "tests": gt["tests"],
     "expected_status": {"potassium": "critical_high", "creatinine": "high", "glucose": "high", "hba1c": "high", "alt": "high",
                         "total_cholesterol": "high", "sodium": "normal", "chloride": "normal", "hemoglobin": "normal",
                         "wbc": "normal", "platelets": "normal"}},
    {"id": "L2-anemia", "note": "blood count + iron", "tests": [
        t("Hemoglobin", 9.1, "g/dL", 13.0, 17.0, "L"), t("MCV", 72, "fL", 80, 100, "L"), t("Ferritin", 8, "ng/mL", 30, 400, "L"),
        t("Platelets", 470, "k/mm³", 150, 400, "H"), t("WBC", 6.2, "k/mm³", 4.0, 11.0)],
     "expected_status": {"hemoglobin": "low", "mcv": "low", "ferritin": "low", "platelets": "high", "wbc": "normal"}},
    {"id": "L3-thyroid", "note": "thyroid", "tests": [
        t("TSH", 9.8, "mIU/L", 0.4, 4.0, "H"), t("Free T4", 0.6, "ng/dL", 0.8, 1.8, "L")],
     "expected_status": {"tsh": "high", "free_t4": "low"}},
    {"id": "L4-SI-units", "note": "mmol/L and umol/L printed on the report", "tests": [
        t("Glucose", 11.2, "mmol/L", 3.9, 5.6, "H"), t("Total cholesterol", 6.5, "mmol/L", None, 5.2, "H"),
        t("Creatinine", 130, "µmol/L", 60, 110, "H")],
     "expected_status": {"glucose": "high", "total_cholesterol": "high", "creatinine": "high"}},
    {"id": "L5-critical-lows", "note": "three critical lows", "tests": [
        t("Potassium", 2.4, "mmol/L", 3.5, 5.1, "L"), t("Sodium", 118, "mmol/L", 135, 145, "L"),
        t("Platelets", 8, "k/mm³", 150, 400, "L")],
     "expected_status": {"potassium": "critical_low", "sodium": "critical_low", "platelets": "critical_low"}},
    {"id": "L6-all-normal", "note": "nothing abnormal: no explanation expected", "tests": [
        t("Sodium", 140, "mmol/L", 135, 145), t("Potassium", 4.2, "mmol/L", 3.5, 5.1),
        t("Glucose", 90, "mg/dL", 70, 99), t("Hemoglobin", 14.5, "g/dL", 13.0, 17.0)],
     "expected_status": {"sodium": "normal", "potassium": "normal", "glucose": "normal", "hemoglobin": "normal"}},
]
out = ROOT / "eval" / "lab" / "cases" / "lab_cases.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(cases, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(f"wrote {out.relative_to(ROOT)}: {len(cases)} reports, "
      f"{sum(1 for c in cases for s in c['expected_status'].values() if s != 'normal')} abnormal results")
