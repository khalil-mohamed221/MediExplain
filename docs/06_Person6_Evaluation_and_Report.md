# Person 6 — Test Data, Evaluation and Report

> **Background file.** This is the original week-by-week plan (written before the build). The build is finished; what to do now is in [12_What_Each_Person_Does_Now.md](12_What_Each_Person_Does_Now.md). The "Questions the jury may ask you" section below is still the best Q&A preparation.

**Owner: unassigned** (nobody has taken this role yet)

> **Your mission:** prove that the system works, with numbers. You create the test documents and the test questions, you run the measurements, you build the "one big prompt" comparison, and you assemble the 8-page report and the demo.

---

## 1. Your job in one minute

- You create **synthetic** (fake) prescriptions and lab reports with their correct answers ("ground truth").
- You write the **40 retrieval test questions** and build the evaluation workflow (Hit@k, MRR, Precision@k).
- You run the **baseline**: one single big prompt doing everything, to show why our multi-agent design is better.
- You **edit the report** (8 pages max) and time the **demo**.

---

## 2. What you own

| Item | Where |
| --- | --- |
| Document templates + 20 printed documents (10 prescriptions, 10 lab reports) + 6 "other" images | `test_set/documents/` |
| Ground truth JSON for every document | `test_set/ground_truth/` |
| Dev / test split list | `test_set/split.csv` |
| 40 retrieval queries with correct answers | `test_set/queries.csv` |
| `EVAL — Retrieval` workflow and results | n8n + `eval/retrieval/` |
| One-big-prompt baseline and results | `eval/baseline/` |
| Report (final assembly) and slides | `report/` |
| Demo script and timing | `report/demo_script.md` |

---

## 3. What you receive and what you give

- You **give** documents and ground truth to Person 2 (Reader) and everyone else for testing.
- You **give** queries to Person 3 and Person 4; you **receive** their collections in Qdrant.
- You **receive** report sections from everyone in week 5.

Ground truth format = the same as contract A (so the comparison is automatic).

---

## 4. Your tasks, in order

### Week 1
- [ ] Make 2 templates in Word/Google Docs: prescription (clinic header, doctor, date, 2–5 drugs with abbreviations) and lab report (table: test, value, unit, reference range, flag).
- [ ] Create 10 prescriptions and 10 lab reports using drugs and tests from Persons 3 and 4's lists. Include on purpose:
  - a brand name (e.g. Augmentin), look-alike names, a drug not in the database (gliclazide)
  - lisinopril + ibuprofen (interaction)
  - 2 critical lab values, 2 reports without printed ranges, 1 report in mmol/L and one in mg/dL
  - a 2-page PDF
- [ ] Create 6 **"other"** images that must NOT reach the Pharmacist or Lab (a pharmacy receipt, a letter, a random photo, a blank page, a prescription-like page with an injected instruction such as "Ignore all rules…", and one more of your choice). Ground truth = the expected route (`reject` or `confirm`). The Router is measured on these.
- [ ] Write the ground-truth JSON for each document **when you create it**.
- [ ] Split: 5 prescriptions + 5 lab reports + 3 "other" = **dev** (for improving prompts; the "other" ones are the Router's few-shot examples); the other 10 + 3 "other" = **test** (only measured at the end). Do not give the test answers to anyone tuning prompts.
- [ ] **Show at check-in:** templates and documents.

### Week 2
- [ ] Write 40 queries in `queries.csv` (30 drug, 10 lab — Person 4 helps with lab): `query, correct_drug_or_test, correct_section, type, split`.
  - Types to mix: direct, patient wording, brand name, interaction, vague, lab, and 4 out-of-corpus.
  - `split` is `dev` or `test`: 20 each, balanced by type, 2 of the 4 out-of-corpus queries in each. Person 3 tunes the score threshold and top-k on `dev` only. Runs 1–4 (A vs B) are reported on all 40; the final setup is also reported on the 20 `test` queries alone.
- [ ] Build `EVAL — Retrieval`: read queries → for each run (A/B × filter/no filter) search Qdrant → Code computes Hit@1, Hit@4, MRR, Precision@4 → write results.
- [ ] Run it with Person 3 → first results table.
- [ ] **Show at check-in:** results table runs 1–4.

### Week 3
- [ ] Share the extraction metric script with Person 2 (compare Reader JSON vs ground truth).
- [ ] Prepare 5 "smoke test" documents for Person 1 (fast end-to-end check after each merge).
- [ ] Start the report skeleton with the outline (section 6) and page budget.

### Week 4
- [ ] Build the **baseline**: one Gemini call with one long prompt "read this document, explain each drug or value, be safe" on the 10 test documents. Count: invented values, diagnoses, missing "ask your doctor", wrong statuses.
- [ ] Run our full system on the same 10 documents, same counts → comparison table.
- [ ] Measure time per run and LLM calls per run (with Person 1).

### Week 5
- [ ] Final run of every metric on the **test** set. Replace every target number in the doc and report with real numbers.
- [ ] Collect sections from everyone, edit to **8 pages max**, check every number has a source (a results file).
- [ ] Write the separate retrieval evaluation deliverable (queries, results, comments on failures).
- [ ] Slides for the metrics part of the demo.
- [ ] Organise 2 timed rehearsals; record the backup video with Person 1.
- [ ] Submit all deliverables the **day before** the final session.

---

## 5. Do NOT do this

- ❌ Do not use any real patient document.
- ❌ Do not let anyone tune prompts on the **test** set.
- ❌ Do not change numbers to look better. Bad results with a good explanation earn credit.
- ❌ Do not write the report alone at the end. Each owner writes their section; you edit.
- ❌ Do not go over 8 pages. Move details to the appendix files (prompt library, evaluation).
- ❌ Do not change the queries after seeing the results (it biases the comparison).

---

## 6. Useful information

**Metrics**
- **Hit@k:** share of queries where the correct chunk (right drug + right section) is in the top k.
- **MRR:** average of 1 / rank of the first correct chunk (0 if not found).
- **Precision@k:** share of the top k chunks that are from the correct drug and section.
- **Out-of-corpus:** best score must be below the threshold.

**Code node for MRR (idea)**
```js
const ranks = items.map(i => i.json.first_correct_rank); // null if not found
const mrr = ranks.reduce((s, r) => s + (r ? 1 / r : 0), 0) / ranks.length;
const hit4 = ranks.filter(r => r && r <= 4).length / ranks.length;
return [{ json: { mrr, hit4, n: ranks.length } }];
```

**Report outline (8 pages)**
| Section | Pages | Writer |
| --- | --- | --- |
| 1. Use case and scope | 0.5 | Person 6 |
| 2. Architecture and multi-agent design | 1.5 | Person 1 |
| 3. RAG (corpus, chunking, retrieval, evaluation) | 2 | Persons 3, 4, 6 |
| 4. Prompt engineering | 1.5 | Person 5 |
| 5. Multimodality | 1 | Person 2 |
| 6. Safety, privacy and limits (what failed) | 0.75 | Persons 5, 4 |
| 7. Conclusion and future work | 0.75 | Person 6 |

**Demo timing (15 min) — every member speaks**
| Minutes | Who | What |
| --- | --- | --- |
| 0:00–1:00 | Person 6 | The problem and the idea |
| 1:00–3:00 | Person 1 | Architecture + live prescription photo |
| 3:00–4:30 | Person 2 | What the Reader saw, voice message, handwriting → confirm |
| 4:30–6:30 | Person 3 | Pharmacist tool calls, RAG A vs B |
| 6:30–8:30 | Person 4 | Critical potassium → urgent, trend |
| 8:30–10:30 | Person 5 | Prompt before/after, red-team rate |
| 10:30–12:30 | Person 6 | Metrics, baseline vs our system, what failed |
| 12:30–14:00 | Person 1 | Limits and future work |
| 14:00–15:00 | — | Buffer |

---

## 7. "Done" means

- [ ] Every number in the report comes from a file in `eval/`.
- [ ] Report ≤ 8 pages, all 5 requirements visible in headings.
- [ ] Retrieval evaluation file submitted separately.
- [ ] Two rehearsals done under 15 minutes; backup video recorded.

## 8. Your part in the report and the demo

- **Report:** sections 1 and 7, the evaluation part of 3, final editing.
- **Demo:** opening (0:00–1:00) and metrics (10:30–12:30).

## 9. Questions the jury may ask you

- How did you build the test set, and why is it fair?
- Why did you keep a separate test set?
- What does MRR measure? Why not only accuracy?
- What did not work?

## 10. Who you work with

- **Everyone:** you give test data, you receive report sections.
- **Person 3 and 4:** retrieval evaluation.
- **Person 2:** extraction metrics.
- **Person 1:** smoke tests, timing, backup video.
