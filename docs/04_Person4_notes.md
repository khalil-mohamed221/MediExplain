# Person 4 — week 1 notes (lab knowledge base, lab rules)

Owner: Person 4. What exists on branch `p4-lab-rag`, how to run it, the choices made and why, and what the team must decide.

## What exists

| File | What it is |
| --- | --- |
| `data/lab_tests.csv` | 46 tests: key, aliases (`K\|Potassium`…), canonical unit, other units, MedlinePlus page |
| `data/unit_conversions.csv` | 47 conversion rules to the canonical unit (glucose, cholesterol, creatinine, HbA1c…) |
| `data/default_ranges.csv` | 46 adult ranges (by sex where it matters), every row with its source URL and review date |
| `data/critical_values.csv` | 11 critical limits from the University of Iowa Health Care list, with the URL |
| `data/corpus/lab_guides.jsonl` | the knowledge base: 171 records (46 tests × up to 4 sections) from 39 MedlinePlus pages, about 229,000 characters |
| `scripts/lab/build_lab_corpus.py` | downloads the pages (cached locally, not committed) and builds the corpus |
| `scripts/lab/lab_rules.template.js` | the lab rules: names, units, ranges, critical check (edit this, not the generated files) |
| `scripts/lab/build_lab_code.py` | puts the CSV tables into the rules code, giving `scripts/lab/lab_rules.js` and `workflows/code/SW_Lab_rules.js` |
| `scripts/lab/test_lab_rules.js` | 18 automatic tests |
| `workflows/code/SW_Lab_rules.js` | paste into the `SW_Lab` Code node (Run Once for All Items) |
| `workflows/code/ING_Lab_split.js` | paste into the `ING — Lab guides` Code node (after the HTTP Request) |

**Commands** (from the repo root):
```
python scripts/check_data.py
python scripts/lab/build_lab_code.py
node scripts/lab/test_lab_rules.js
python scripts/lab/build_lab_corpus.py
```

## Choices made, and why

- **Code decides the status, never the LLM.** LLMs make arithmetic and unit mistakes; a medical comparison must be exact and repeatable.
- **The printed range always wins.** The default range is used only when the report prints none, and the output then says `range_source: "default"`.
- **Critical limits are compared in the canonical unit.** Glucose 2.5 mmol/L = 45 mg/dL, which is below the 50 mg/dL limit, so it is critical.
- **Strict vs inclusive limits follow the source.** Chemistry uses "less than / greater than": potassium 6.2 is high, 6.3 is critical. Hematology uses "≤ / ≥": Hb 6.0 is critical. `critical_values.csv` has no column for this, so the code keeps the list of inclusive tests (`INCLUSIVE_CRITICAL`).
- **One chunk per question section, no extra splitting.** Sections are 200–3,200 characters (median 1,224), at most about 800 tokens, so one idea fits in one chunk. The page's questions ("What do the results mean?") match what patients ask.
- **"What is …?" is merged into `used_for`.** The data dictionary allows 4 lab sections only, and the definition of the substance ("Potassium is a mineral…") is what the explanation needs most.
- **Shared pages are stored once per test.** Examples: RBC indices for MCV/MCH/MCHC, cholesterol for total/LDL/HDL, PT/INR. This way the Qdrant filter `metadata.test_name = <test key>` always finds the page. The CBC and liver-panel overview pages are not used, because no test key points to them.
- **Default ranges with no upper limit are left out.** `check_data.py` needs both bounds. "Below 150" ranges are stored as 0–150. HDL ("below 40/50 is low") has no upper bound, so it has no default row. HDL is still checked when the report prints its range.
- **Contract C is unchanged.** `SW_Lab_rules.js` adds internal fields (`value_std`, `unit_std`, `guide_url`, `notes`) for the Lab agent and `SW_History`. Then `toContractC()` strips them. A test checks the result equals `contracts/examples/lab/expected_output.json`.
- **When the patient's sex is unknown, the widest adult range is used, with a note.** Contract A has no sex field.

## For the team

1. **medo:** `OWNERS.md` still lists asma as Person 4. Also, `data/unit_conversions.csv` is new, so it should go in `data/README.md` and `check_data.py` (columns: `test,from_unit,to_unit,multiply_by,add,note`).
2. **asma:** branch `p5-prompts-safety` also writes `data/critical_values.csv`, with display names (`Potassium`) and `mEq/L`, which fail `check_data.py`. This branch has the same 8 limits with test keys, canonical units and source URLs, plus magnesium, CO2 and hematocrit from the same list. Please keep this version when merging.
3. **Everyone:** is history/trends (`SW_History`, `/delete`) core or a stretch goal? The answer decides weeks 3–4 for Person 4 and the demo slot.
4. **Person 2:** if a document shows the patient's sex, an optional `sex` field in contract A would let the code use the right range (hemoglobin, creatinine, ferritin…).
5. **Person 6:** the 2 reports "without printed ranges" should use tests that have defaults: potassium, sodium, glucose, creatinine, hemoglobin.

## Next (weeks 2–3)

- Load `lab_guides` into Qdrant from n8n, with the same embedding model as the drug team (not chosen yet).
- Write the 10 lab queries in `test_set/queries.csv`, using sections `used_for`, `why_needed`, `results_meaning`, `other_info`.
- Lab agent prompt: explain only **abnormal** values, using only the retrieved text. Normal values get a short fixed sentence, which saves LLM calls on the free tier.
- `SW_History`, if the team says it is core.
