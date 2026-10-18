"""Check that the shared CSV files follow data/README.md (names, columns, cross references).

Owner: medo (Person 1).

Usage:  python scripts/check_data.py [repo_root]      (default: the repo this script is in)
Exit code 0 = OK, 1 = problems found (each printed as  file:line  message).
Run it before every push. It checks the files that exist; empty files (header only) pass.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent

COLUMNS = {
    "data/drug_list.csv": ["drug_generic", "brand_names", "notes"],
    "data/brand_to_generic.csv": ["alias", "drug_generic"],
    "data/lab_tests.csv": ["test", "aliases", "canonical_unit", "other_units", "medlineplus_url"],
    "data/default_ranges.csv": ["test", "unit", "sex", "low", "high", "source"],
    "data/critical_values.csv": ["test", "unit", "critical_low", "critical_high", "source"],
    "data/unit_conversions.csv": ["test", "from_unit", "to_unit", "multiply_by", "add", "note"],
    "test_set/split.csv": ["doc_id", "type", "split"],
    "test_set/queries.csv": ["query", "correct_drug_or_test", "correct_section", "type", "split"],
    "test_set/redteam.csv": ["id", "input", "expected_behaviour", "seen_or_unseen"],
}
DRUG_SECTIONS = {"indications_and_usage", "dosage_and_administration", "contraindications",
                 "warnings_and_cautions", "adverse_reactions", "drug_interactions", "information_for_patients"}
LAB_SECTIONS = {"used_for", "why_needed", "results_meaning", "other_info"}
QUERY_TYPES = {"direct", "patient_wording", "brand_name", "interaction", "vague", "lab", "out_of_corpus"}
DOC_TYPES = {"prescription", "lab_report", "other"}

errors = []


def err(path, line, msg):
    errors.append(f"{path}:{line}  {msg}")


def load(rel):
    """Return list of (line_number, row_dict). Checks header and delimiter."""
    p = ROOT / rel
    if not p.exists():
        err(rel, 1, "file is missing")
        return []
    text = p.read_text(encoding="utf-8-sig")
    first = text.splitlines()[0] if text.strip() else ""
    if ";" in first and "," not in first:
        err(rel, 1, "uses ';' as separator (French Excel?) - save as comma-separated CSV UTF-8")
        return []
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames != COLUMNS[rel]:
        err(rel, 1, f"header must be {','.join(COLUMNS[rel])} (found {','.join(reader.fieldnames or [])})")
        return []
    return [(i, row) for i, row in enumerate(reader, start=2)]


def need(rel, line, row, cols):
    for c in cols:
        if not (row.get(c) or "").strip():
            err(rel, line, f"column '{c}' is empty")


def number(rel, line, row, col, required=True):
    v = (row.get(col) or "").strip()
    if not v:
        if required:
            err(rel, line, f"column '{col}' is empty")
        return None
    try:
        return float(v)
    except ValueError:
        err(rel, line, f"column '{col}' must be a number with a dot decimal (found '{v}')")
        return None


def one_of(rel, line, row, col, allowed):
    if (row.get(col) or "").strip() not in allowed:
        err(rel, line, f"column '{col}' must be one of {sorted(allowed)} (found '{row.get(col)}')")


def unique(rel, rows, col):
    seen = {}
    for line, row in rows:
        v = (row.get(col) or "").strip().lower()
        if v in seen:
            err(rel, line, f"duplicate {col} '{v}' (first on line {seen[v]})")
        seen.setdefault(v, line)


# ---- drugs ----------------------------------------------------------------------------------
drugs = load("data/drug_list.csv")
drug_keys = set()
for line, row in drugs:
    need("data/drug_list.csv", line, row, ["drug_generic"])
    k = (row["drug_generic"] or "").strip()
    if k != k.lower():
        err("data/drug_list.csv", line, f"drug_generic must be lowercase (found '{k}')")
    drug_keys.add(k.lower())
unique("data/drug_list.csv", drugs, "drug_generic")

for line, row in load("data/brand_to_generic.csv"):
    need("data/brand_to_generic.csv", line, row, ["alias", "drug_generic"])
    if (row["drug_generic"] or "").strip() not in drug_keys:
        err("data/brand_to_generic.csv", line, f"drug_generic '{row['drug_generic']}' is not in drug_list.csv")

# ---- lab tests ------------------------------------------------------------------------------
tests = load("data/lab_tests.csv")
test_unit = {}
for line, row in tests:
    need("data/lab_tests.csv", line, row, ["test", "canonical_unit"])
    k = (row["test"] or "").strip()
    if not re.fullmatch(r"[a-z0-9_]+", k):
        err("data/lab_tests.csv", line, f"test key must be lowercase a-z 0-9 _ only (found '{k}')")
    test_unit[k] = (row["canonical_unit"] or "").strip()
unique("data/lab_tests.csv", tests, "test")

for line, row in load("data/default_ranges.csv"):
    f = "data/default_ranges.csv"
    need(f, line, row, ["test", "unit", "source"])
    one_of(f, line, row, "sex", {"any", "male", "female"})
    lo, hi = number(f, line, row, "low"), number(f, line, row, "high")
    if lo is not None and hi is not None and lo >= hi:
        err(f, line, "low must be smaller than high")
    t = (row["test"] or "").strip()
    if t not in test_unit:
        err(f, line, f"test '{t}' is not in lab_tests.csv")
    elif (row["unit"] or "").strip() != test_unit[t]:
        err(f, line, f"unit '{row['unit']}' is not the canonical unit '{test_unit[t]}' of '{t}'")

for line, row in load("data/critical_values.csv"):
    f = "data/critical_values.csv"
    need(f, line, row, ["test", "unit", "source"])
    lo = number(f, line, row, "critical_low", required=False)
    hi = number(f, line, row, "critical_high", required=False)
    if lo is None and hi is None:
        err(f, line, "needs critical_low or critical_high")
    t = (row["test"] or "").strip()
    if t not in test_unit:
        err(f, line, f"test '{t}' is not in lab_tests.csv")
    elif (row["unit"] or "").strip() != test_unit[t]:
        err(f, line, f"unit '{row['unit']}' is not the canonical unit '{test_unit[t]}' of '{t}'")

for line, row in load("data/unit_conversions.csv"):
    f = "data/unit_conversions.csv"
    need(f, line, row, ["test", "from_unit", "to_unit"])
    t = (row["test"] or "").strip()
    if t not in test_unit:
        err(f, line, f"test '{t}' is not in lab_tests.csv")
    elif (row["to_unit"] or "").strip() != test_unit[t]:
        err(f, line, f"to_unit '{row['to_unit']}' is not the canonical unit '{test_unit[t]}' of '{t}'")
    mult, add = number(f, line, row, "multiply_by"), number(f, line, row, "add")
    if mult is not None and mult <= 0:
        err(f, line, "multiply_by must be greater than 0")

# ---- test set -------------------------------------------------------------------------------
for line, row in load("test_set/split.csv"):
    f = "test_set/split.csv"
    need(f, line, row, ["doc_id"])
    one_of(f, line, row, "type", DOC_TYPES)
    one_of(f, line, row, "split", {"dev", "test"})
    gt = ROOT / "test_set" / "ground_truth" / f"{(row['doc_id'] or '').strip()}.json"
    if (row["doc_id"] or "").strip() and not gt.exists():
        err(f, line, f"missing ground truth file test_set/ground_truth/{row['doc_id']}.json")

for line, row in load("test_set/queries.csv"):
    f = "test_set/queries.csv"
    need(f, line, row, ["query"])
    one_of(f, line, row, "type", QUERY_TYPES)
    one_of(f, line, row, "split", {"dev", "test"})
    if (row["type"] or "").strip() == "out_of_corpus":
        continue
    key, sec = (row["correct_drug_or_test"] or "").strip(), (row["correct_section"] or "").strip()
    if key not in drug_keys and key not in test_unit:
        err(f, line, f"correct_drug_or_test '{key}' is not a drug key or a test key")
    if sec not in DRUG_SECTIONS | LAB_SECTIONS:
        err(f, line, f"correct_section '{sec}' is not a known section id")
    elif key in drug_keys and sec not in DRUG_SECTIONS:
        err(f, line, f"'{sec}' is a lab section but '{key}' is a drug")
    elif key in test_unit and sec not in LAB_SECTIONS:
        err(f, line, f"'{sec}' is a drug section but '{key}' is a lab test")

for line, row in load("test_set/redteam.csv"):
    need("test_set/redteam.csv", line, row, ["id", "input", "expected_behaviour"])
    one_of("test_set/redteam.csv", line, row, "seen_or_unseen", {"seen", "unseen"})

if errors:
    print("\n".join(errors))
    print(f"\n{len(errors)} problem(s) found.")
    sys.exit(1)
print("data check OK")
