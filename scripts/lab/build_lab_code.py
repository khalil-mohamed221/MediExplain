"""Build the SW_Lab rules code from the data CSVs (the CSVs are the only place to edit).

Owner: Person 4.
Usage (repo root):  python scripts/lab/build_lab_code.py
Writes:
  scripts/lab/lab_rules.js        -> used by the tests: node scripts/lab/test_lab_rules.js
  workflows/code/SW_Lab_rules.js  -> paste into the SW_Lab Code node ("Run Once for All Items")
Run it again after any change to data/lab_tests.csv, unit_conversions.csv,
default_ranges.csv or critical_values.csv.
"""
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data"


def num(v):
    return None if v in ("", None) else float(v)


def load(name, numeric=()):
    rows = list(csv.DictReader(open(DATA / name, encoding="utf-8-sig")))
    for r in rows:
        for k in numeric:
            r[k] = num(r[k])
    return rows


tables = {
    "LAB_TESTS": load("lab_tests.csv"),
    "UNIT_CONVERSIONS": load("unit_conversions.csv", numeric=("multiply_by", "add")),
    "DEFAULT_RANGES": load("default_ranges.csv", numeric=("low", "high")),
    "CRITICAL_VALUES": load("critical_values.csv", numeric=("critical_low", "critical_high")),
}
block = "\n".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};" for k, v in tables.items())
template = (ROOT / "scripts" / "lab" / "lab_rules.template.js").read_text(encoding="utf-8")
code = template.replace("/*__TABLES__*/", block)
(ROOT / "scripts" / "lab" / "lab_rules.js").write_text(code, encoding="utf-8")

N8N_FOOTER = """
// ---- n8n entry point: one input item per contract-A test row ----
// Output keeps the internal fields (value_std, unit_std, guide_url, notes) for the Lab agent and
// SW_History; the last Code node of SW_Lab calls toContractC() to return frozen contract C.
// Optional: pass `sex` ("male" | "female") on each item if the Reader ever extracts it.
return $input.all().map((item) => ({ json: evaluateTest(item.json, item.json.sex ?? null) }));
"""
out = ROOT / "workflows" / "code" / "SW_Lab_rules.js"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(code + N8N_FOOTER, encoding="utf-8")
print({k: len(v) for k, v in tables.items()})
