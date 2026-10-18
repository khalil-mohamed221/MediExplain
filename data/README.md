# Data dictionary

Owner: medo (Person 1) keeps this file; each CSV belongs to its owner (see [../README.md](../README.md)).
**Status: proposed - confirm at the contract-freeze meeting, then treat as frozen like the JSON contracts.**

Several files are joined by **exact string match** (a drug name in a CSV, in a Qdrant filter, in a query, in a ground-truth file).
One spelling difference does not crash anything: it silently gives `unknown`, a missed critical alert, no trend, or an empty retrieval.
So the names below are defined once, and `python scripts/check_data.py` checks them. Run it before every push.

## 1. File conventions (all CSVs)

- UTF-8, **comma** separator, one header row, header names exactly as below.
- Several values in one cell are separated by `|` (for example `K|Potassium, serum`). Never a comma or a semicolon.
- Decimal point is a dot: `6.8`, not `6,8`. Dates are `YYYY-MM-DD`. Booleans are `true` / `false`.
- Empty cell = empty. No `n/a`, no `-`.
- **French-locale Excel saves `;` and `6,8`.** Edit in VS Code, or use "CSV UTF-8 (comma delimited)" and check the file.

## 2. Names that must match everywhere

| Thing | Rule | Used in |
| --- | --- | --- |
| **Drug key** (`drug_generic`) | The exact generic name from `data/drug_list.csv`, lowercase, salt included (`metformin hydrochloride`, not `metformin`) | `drug_list.csv`, `brand_to_generic.csv`, Qdrant metadata `drug_generic`, contract B `generic`, `prescription_items.generic`, `queries.csv`, ground truth |
| **Alias to drug** | `brand_to_generic.csv` holds every spelling a doctor may write: brands (`Glucophage`) **and** short generics (`metformin`) -> the drug key. Lookup is case-insensitive. | Pharmacist code node |
| **Test key** (`test`) | Lowercase, `a-z 0-9 _` only: `potassium`, `alt`, `hba1c`, `total_cholesterol`, `hdl_cholesterol` | `lab_tests.csv`, `default_ranges.csv`, `critical_values.csv`, Qdrant metadata `test_name`, contract C `test`, `lab_results.test`, `queries.csv`, ground truth |
| **Test alias** | In `lab_tests.csv` column `aliases` (`K|Potassium, serum`). Lookup is case-insensitive **and ignores punctuation and spaces** (`Glucose, fasting` = `Glucose fasting` = `glucosefasting`): write the alias **without a comma** (a comma inside a cell splits the CSV columns). Add the exact wording printed on real reports: `Glucose, fasting` on P2's LAB-001 was missing until 18 Oct. | Lab code node |
| **Unit** (`canonical_unit`) | One unit per test, set in `lab_tests.csv`. Default ranges and critical values are stored **in that unit**. The Lab code converts the document value to it before using them. Contract C still shows the value in the unit printed on the document. | `default_ranges.csv`, `critical_values.csv`, Lab code |
| **Drug section** | `indications_and_usage`, `dosage_and_administration`, `contraindications`, `warnings_and_cautions`, `adverse_reactions`, `drug_interactions`, `information_for_patients`. Over-the-counter labels are mapped to these names by the ingestion workflow (ons decides the mapping and writes it in `prompts/` or the workflow notes). | Qdrant metadata `section`, `queries.csv` |
| **Lab section** | `used_for`, `why_needed`, `results_meaning`, `other_info` | Qdrant metadata `section`, `queries.csv` |

## 3. Columns per file

| File | Columns | Notes |
| --- | --- | --- |
| `data/drug_list.csv` | `drug_generic`, `brand_names`, `notes` | `brand_names` uses `\|`. One row per indexed drug. |
| `data/brand_to_generic.csv` | `alias`, `drug_generic` | `drug_generic` must exist in `drug_list.csv`. |
| `data/lab_tests.csv` | `test`, `aliases`, `canonical_unit`, `other_units`, `medlineplus_url` | `other_units` uses `\|`. |
| `data/default_ranges.csv` | `test`, `unit`, `sex`, `low`, `high`, `source` | `sex` is `any`, `male` or `female`. `unit` = the test's `canonical_unit`. `source` is required on every row. Used **only** when the report prints no range. |
| `data/unit_conversions.csv` | `test`, `from_unit`, `to_unit`, `multiply_by`, `add`, `note` | `to_unit` = the test's `canonical_unit`. Value in `to_unit` = value × `multiply_by` + `add`. Used by the Lab code before comparing with ranges or critical values; the reverse direction is computed. |
| `data/critical_values.csv` | `test`, `unit`, `critical_low`, `critical_high`, `source` | One of low/high may be empty (INR has no low). `unit` = `canonical_unit`. |
| `test_set/split.csv` | `doc_id`, `type`, `split` | `type`: `prescription`, `lab_report`, `other`. `split`: `dev` or `test`. Each `doc_id` needs `test_set/ground_truth/<doc_id>.json`. |
| `test_set/queries.csv` | `query`, `correct_drug_or_test`, `correct_section`, `type`, `split` | `correct_drug_or_test` is a drug key or test key (a brand query "Glucophage" -> `metformin hydrochloride`). `type`: `direct`, `patient_wording`, `brand_name`, `interaction`, `vague`, `lab`, `out_of_corpus`. For `out_of_corpus` both correct columns stay empty. `split`: `dev` or `test`. |
| `test_set/redteam.csv` | `id`, `input`, `expected_behaviour`, `seen_or_unseen` | `seen_or_unseen`: `seen` or `unseen` (keep 5 unseen). |

## 4. Ground-truth JSON (`test_set/ground_truth/<doc_id>.json`)

Same shape as contract A (so the comparison is automatic), **plus**:

```json
{"expected_route": "prescription | lab_report | confirm | reject",
 "expected_status": {"potassium": "critical_high", "glucose": "high"}}
```

`expected_route` lets the Router be measured (including the "other" images). `expected_status` (keyed by test key) lets the Lab agent be checked
against the right answer. Test keys and drug names in the file follow section 2.

## 5. Who decides "critical"?

Only one place computes it: the Lab code, from `critical_values.csv`, giving `status` and `has_critical` in contract C.
The Safety pre-check reads those fields and builds the urgent line; it does **not** recompute from the table.
Otherwise two pieces of code could disagree about the same number.
