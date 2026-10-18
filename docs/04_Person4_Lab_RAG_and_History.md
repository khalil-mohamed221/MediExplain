# Person 4 — Lab Knowledge Base, Lab Agent and History

> **Background file.** This is the original week-by-week plan (written before the build). The build is finished; what to do now is in [12_What_Each_Person_Does_Now.md](12_What_Each_Person_Does_Now.md). The "Questions the jury may ask you" section below is still the best Q&A preparation.

> **Your mission:** make lab reports understandable and trackable. You build the lab-test knowledge base, the Lab agent (low / normal / high / critical + plain explanation) and the patient history that shows how results change over time.

---

## 1. Your job in one minute

- You build a small knowledge base from **MedlinePlus** lab-test pages (plain English, written for patients).
- You write the **comparisons in code**: unit conversion, value vs range, critical values. The LLM never does the maths.
- You build the **Lab agent**: it explains what a low or high value usually means, using only the knowledge base.
- You build the **History**: every value is saved in Postgres; next time, the patient sees the trend ("HbA1c 7.2% → 6.8%").

---

## 2. What you own

| Item | Where |
| --- | --- |
| `ING — Lab guides` ingestion workflow | n8n |
| Qdrant collection `lab_guides` | Qdrant |
| Lab test list with aliases and units | `data/lab_tests.csv` |
| Default adult ranges (each row with its source) | `data/default_ranges.csv` |
| Critical values table (shared with Person 5) | `data/critical_values.csv` |
| `SW_Lab` and `SW_History` sub-workflows + Lab prompt | n8n + `prompts/LAB.md` |
| Postgres tables (with Person 1) | database `mediexplain` |

---

## 3. What you receive and what you give

- Receives (from MAIN): `{"tests": [ ...contract A tests... ], "user_hash": "...", "doc_date": "2026-10-17"}`
- Gives: **contract C**

```json
{"tests": [{"name_on_doc": "K", "test": "potassium", "value": 6.8, "unit": "mmol/L",
            "ref_low": 3.5, "ref_high": 5.1, "range_source": "printed",
            "status": "critical_high",
            "explanation": "...",
            "previous": {"value": 4.6, "unit": "mmol/L", "date": "2026-08-12"}}],
 "has_critical": true}
```

`status` is one of: `low`, `normal`, `high`, `critical_low`, `critical_high`, `unknown`.

---

## 4. Your tasks, in order

### Week 1
- [ ] Fill `data/lab_tests.csv` with the ~40 tests (list in section 6): name, aliases, usual units, MedlinePlus URL.
- [ ] Start `data/default_ranges.csv` (adult ranges) — one source per row. Used **only** when the report prints no range.
- [ ] With Person 5, fill `data/critical_values.csv` (the starting values are in `05_Person5_Prompts_and_Safety.md`, section 6).
- [ ] **Show at check-in:** test list + URLs.

### Week 2
- [ ] Build `ING — Lab guides`: Manual Trigger → read URLs → Loop → HTTP Request → Wait 1 s → Code that splits the page by its `<h2>` questions → Embeddings → Qdrant `lab_guides`.
- [ ] Keep these sections: "What is it used for?", "Why do I need…?", "What do the results mean?", "Is there anything else I need to know…?". Drop "References" and "Related…".
- [ ] Metadata: `test_name`, `aliases`, `section`, `url`.
- [ ] Write the 10 lab test queries for Person 6's evaluation (e.g. "What does a high ALT mean?").
- [ ] With Person 1: create the 4 tables (SQL in section 6).
- [ ] **Show at check-in:** `lab_guides` built, first lab retrieval results.

### Week 3
- [ ] Build `SW_Lab`: trigger → Split Out (one item per test) → Code: normalise the name (aliases), convert units, compare to range, check critical → AI Agent (Lab) with the Qdrant `lab_guides` tool for the explanation → Aggregate → contract C.
- [ ] Build `SW_History`: insert the document and values; select the previous value of each test.
- [ ] Lab prompt v1, then v2 after failures (with Person 5).
- [ ] Test with pinned inputs (3 lab reports), then replace the stub in the shared n8n.
- [ ] **Show at check-in:** a lab report giving correct low/high/critical for every row.

### Week 4
- [ ] Trend text: "compared with 12 Aug: 4.6 → 6.8 mmol/L (higher)". Only when the units match after conversion.
- [ ] Unit test set: same report in mmol/L and mg/dL must give the same statuses.
- [ ] Missing-range test: report without printed ranges uses defaults and says so.
- [ ] `/delete` really removes all rows of the user (test it).

### Week 5
- [ ] Write the lab part of report section 3 and the privacy part of section 6.

---

## 5. Do NOT do this

- ❌ Do not let the LLM compare numbers or convert units. Code only.
- ❌ Do not use the default range when the report prints its own range.
- ❌ Do not compare two values with different units without converting first.
- ❌ Do not write a diagnosis ("you have kidney disease"). Explain what the value **can be linked to** and refer to the doctor.
- ❌ Do not store images, names or the real Telegram ID. Store a hash.
- ❌ Do not decide "critical" with the LLM. The critical table decides.

---

## 6. Useful information

**Lab tests and their MedlinePlus pages** (base: `https://medlineplus.gov/lab-tests/<slug>/`, checked 17 Oct 2026)

| Group | Slugs |
| --- | --- |
| Blood count | `complete-blood-count-cbc`, `hemoglobin-test`, `hematocrit-test`, `white-blood-count-wbc`, `platelet-tests`, `red-blood-cell-rbc-count`, `red-blood-cell-rbc-indices` |
| Sugar | `blood-glucose-test`, `hemoglobin-a1c-hba1c-test` |
| Kidney | `creatinine-test`, `bun-blood-urea-nitrogen`, `estimated-glomerular-filtration-rate-egfr-and-gfr-tests`, `uric-acid-test`, `microalbumin-creatinine-ratio` |
| Electrolytes | `potassium-blood-test`, `sodium-blood-test`, `chloride-blood-test`, `calcium-blood-test`, `magnesium-blood-test`, `phosphate-in-blood`, `electrolyte-panel` |
| Liver | `alt-blood-test`, `ast-test`, `alkaline-phosphatase`, `bilirubin-blood-test`, `albumin-blood-test`, `gamma-glutamyl-transferase-ggt-test`, `liver-function-tests` |
| Lipids | `cholesterol-levels`, `triglycerides-test` |
| Thyroid | `tsh-thyroid-stimulating-hormone-test`, `thyroxine-t4-test`, `triiodothyronine-t3-tests` |
| Other | `ferritin-blood-test`, `iron-tests`, `vitamin-d-test`, `vitamin-b-test`, `c-reactive-protein-crp-test`, `erythrocyte-sedimentation-rate-esr`, `prothrombin-time-test-and-inr-ptinr`, `prostate-specific-antigen-psa-test` |

**Aliases to support (examples):** K = potassium · Na = sodium · Hb, Hgb = hemoglobin · WBC = white blood count · PLT = platelets · FBG, GLU = glucose · A1c = HbA1c · SGPT = ALT · SGOT = AST · Creat = creatinine · BUN / urea.

**Unit conversions (code)**
| Test | Conversion |
| --- | --- |
| Glucose | mg/dL = mmol/L × 18.0 |
| Total, HDL, LDL cholesterol | mg/dL = mmol/L × 38.67 |
| Triglycerides | mg/dL = mmol/L × 88.57 |
| Creatinine | mg/dL = µmol/L ÷ 88.4 |
| Calcium | mg/dL = mmol/L × 4.008 |
| Potassium, sodium, chloride | mEq/L = mmol/L (same number) |
| Hemoglobin | g/dL = g/L ÷ 10 |

**Status rule (code)**
```
if critical_low exists and value <= critical_low  -> critical_low
elif critical_high exists and value >= critical_high -> critical_high
elif value < ref_low  -> low
elif value > ref_high -> high
else -> normal          (no range at all -> unknown)
```

**Tables (run once in the `mediexplain` database)**
```sql
CREATE TABLE users (user_hash TEXT PRIMARY KEY, consent BOOLEAN DEFAULT false,
                    created_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE documents (id SERIAL PRIMARY KEY,
                        user_hash TEXT REFERENCES users ON DELETE CASCADE,
                        doc_type TEXT, doc_date DATE, received_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE lab_results (id SERIAL PRIMARY KEY,
                          document_id INT REFERENCES documents ON DELETE CASCADE,
                          test TEXT, value NUMERIC, unit TEXT,
                          ref_low NUMERIC, ref_high NUMERIC, status TEXT);
CREATE TABLE prescription_items (id SERIAL PRIMARY KEY,
                          document_id INT REFERENCES documents ON DELETE CASCADE,
                          generic TEXT, strength TEXT, dose TEXT, frequency TEXT, duration TEXT);
```

**Previous value of a test**
```sql
SELECT r.value, r.unit, d.doc_date
FROM lab_results r JOIN documents d ON d.id = r.document_id
WHERE d.user_hash = $1 AND r.test = $2 AND d.id <> $3
ORDER BY d.doc_date DESC, d.received_at DESC LIMIT 1;
```

**User hash:** use n8n's **Crypto** node (SHA256 of Telegram user ID + a secret word kept in `.env`).

**Course link you can quote:** history is the agent's long-term (episodic) memory, not RAG. RAG = knowledge written by others; memory = the user's own past (Chapter 7).

---

## 7. "Done" means

- [ ] `lab_guides` built from one click.
- [ ] Every row of the 10 test lab reports gets the right status (check against ground truth).
- [ ] Same result in mmol/L and mg/dL.
- [ ] Trend shown when there is a previous value; `/delete` wipes everything.

## 8. Your part in the report and the demo

- **Report:** lab part of section 3 (corpus, sections, retrieval) + privacy in section 6.
- **Demo (minutes 6:30–8:30):** send a lab report with potassium 6.8 → urgent message first; send a second report from the same patient → trend line.

## 9. Questions the jury may ask you

- Why compare values in code and not with the LLM?
- What if the lab report has no reference range?
- Is the history RAG? (No: memory.)
- How do you protect the patient's data?

## 10. Who you work with

- **Person 5:** critical values table, Lab prompt, safety rules.
- **Person 6:** lab test queries, test lab reports and ground truth.
- **Person 1:** database setup and merging.
- **Person 2:** the Reader gives you the values, units and ranges.
