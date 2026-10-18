#!/usr/bin/env python3
"""
Extraction metrics for the Reader (Person 2, eval/extraction/).

Compare one or more Reader outputs against the ground truth and print the
numbers that go in the prompt library and in report section 5.

Usage
    python3 eval/extraction/score_extraction.py eval/extraction/runs/v1 test_set/ground_truth
    python3 eval/extraction/score_extraction.py eval/extraction/runs/v2 test_set/ground_truth --csv eval/extraction/v2.csv

`eval/extraction/runs/<version>/` holds one JSON file per document, named like the ground-truth
file it corresponds to (RX-001.json, LAB-001.json, ...), containing exactly what
SW_Reader returned.
"""
import argparse
import json
import pathlib
import re
import sys

DRUG_FIELDS = ["strength", "dose", "frequency", "duration"]
TEST_FIELDS = ["value", "unit", "ref_low", "ref_high"]


def norm(v):
    """Loose comparison: case and spacing should not count as an error."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return " ".join(str(v).lower().replace("-", " ").split())


def match_by_name(pred_items, true_items):
    """Pair predicted items to true items by name; returns (pairs, missed, spurious)."""
    remaining = list(pred_items)
    pairs, missed = [], []
    for t in true_items:
        tn = norm(t.get("name"))
        hit = next((p for p in remaining if norm(p.get("name")) == tn), None)
        if hit is None:
            missed.append(t)
        else:
            remaining.remove(hit)
            pairs.append((hit, t))
    return pairs, missed, remaining


def score(pred, true):
    r = {
        "name_tp": 0, "name_fp": 0, "name_fn": 0,
        "fields_ok": 0, "fields_total": 0,
        "invented": 0, "doc_type_ok": 0,
    }
    r["doc_type_ok"] = int(pred.get("doc_type_guess") == true.get("doc_type_guess"))

    for key, fields in (("drugs", DRUG_FIELDS), ("tests", TEST_FIELDS)):
        pairs, missed, spurious = match_by_name(pred.get(key, []), true.get(key, []))
        r["name_tp"] += len(pairs)
        r["name_fn"] += len(missed)
        r["name_fp"] += len(spurious)
        for p, t in pairs:
            for f in fields:
                r["fields_total"] += 1
                if norm(p.get(f)) == norm(t.get(f)):
                    r["fields_ok"] += 1
                # An invented value: the truth says the field is not on the page
                # (null) but the Reader returned something anyway.
                if t.get(f) is None and p.get(f) is not None:
                    r["invented"] += 1
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("truth_dir")
    ap.add_argument("--csv")
    a = ap.parse_args()

    run, truth = pathlib.Path(a.run_dir), pathlib.Path(a.truth_dir)
    files = sorted(run.glob("*.json"))
    if not files:
        sys.exit(f"no JSON files in {run}")

    rows, tot = [], {k: 0 for k in
                     ["name_tp", "name_fp", "name_fn", "fields_ok",
                      "fields_total", "invented", "doc_type_ok"]}

    for f in files:
        # Degraded copies (RX-001_blur.json) are scored against the clean document's truth.
        tf = truth / re.sub(r"_(blur|angle|shadow)$", "", f.stem)
        tf = tf.with_suffix(".json")
        if not tf.exists():
            print(f"!! no ground truth for {f.name}, skipped")
            continue
        # strict=False: raw model output can hold line breaks inside strings (wrapped table cells).
        s = score(json.loads(f.read_text(encoding="utf-8"), strict=False),
                  json.loads(tf.read_text(encoding="utf-8")))
        for k in tot:
            tot[k] += s[k]
        acc = s["fields_ok"] / s["fields_total"] if s["fields_total"] else 0
        rows.append((f.stem, s, acc))
        print(f"{f.stem:12} names {s['name_tp']}tp/{s['name_fp']}fp/{s['name_fn']}fn  "
              f"fields {s['fields_ok']}/{s['fields_total']} ({acc:.0%})  "
              f"invented {s['invented']}")

    p = tot["name_tp"] / (tot["name_tp"] + tot["name_fp"]) if tot["name_tp"] + tot["name_fp"] else 0
    rec = tot["name_tp"] / (tot["name_tp"] + tot["name_fn"]) if tot["name_tp"] + tot["name_fn"] else 0
    facc = tot["fields_ok"] / tot["fields_total"] if tot["fields_total"] else 0

    print("\n" + "=" * 58)
    print(f"documents            {len(rows)}")
    print(f"name precision       {p:.1%}")
    print(f"name recall          {rec:.1%}")
    print(f"field exact-match    {facc:.1%}  ({tot['fields_ok']}/{tot['fields_total']})")
    print(f"INVENTED VALUES      {tot['invented']}      <- must reach 0")
    print(f"doc_type correct     {tot['doc_type_ok']}/{len(rows)}")
    print("=" * 58)

    if a.csv:
        import csv
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["doc", "name_tp", "name_fp", "name_fn",
                        "fields_ok", "fields_total", "field_acc", "invented"])
            for stem, s, acc in rows:
                w.writerow([stem, s["name_tp"], s["name_fp"], s["name_fn"],
                            s["fields_ok"], s["fields_total"], f"{acc:.4f}", s["invented"]])
        print(f"wrote {a.csv}")


if __name__ == "__main__":
    main()
