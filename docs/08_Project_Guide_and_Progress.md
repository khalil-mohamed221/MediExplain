# MediExplain — Project Guide and Progress Log

Owner: medo (Person 1). Kept up to date after every merge or build step.
**What this file is:** (1) what the teacher expects in the final presentation, mapped to what we have and
where the evidence is; (2) the full process, step by step, with what was done and why; (3) short
explanations so you can defend every part in the Q&A.

Last update: 2026-10-18.

---

## 1. What the teacher expects (final presentation)

15–20 min presentation + 10 min questions. **Every member presents and must be able to answer about any
part.** The teacher values *technical justification, evaluation and evidence of iterative improvement*
over complexity: say **why** you chose something and **what you learned from failures**.

| # | Teacher's section | What we show | Evidence (files) | Status |
| --- | --- | --- | --- | --- |
| 1 | Introduction and use case | Patients cannot read prescriptions/lab reports; a Telegram bot explains them safely in plain English + voice. Never diagnoses, never changes a dose. | `report/` section 1 (to write) | ⬜ to write |
| 2 | Architecture and automation workflow | n8n: Telegram → Reader → Router → Pharmacist or Lab → Safety → Writer → Safety → Voice. One sub-workflow per piece; contracts between them. | `docs/07_MASTER_PLAN_All_Members.md` §4–5, `contracts/`, `workflows/` | 🟡 pieces exist, `MAIN` not built yet |
| 3 | Prompt engineering | Prompt library with before/after per key prompt, techniques named, real failures. | `prompts/LIBRARY.md`, `prompts/READER.md` (v1→v2 measured), `prompts/ROUTER.md` | 🟡 Reader ✅, Router ✅, Pharmacist/Lab/Writer/Safety to do |
| 4 | RAG | openFDA drug labels + MedlinePlus lab pages; chunking A (fixed 1,500/200) vs B (by section); Gemini embeddings; Qdrant; retrieval evaluation with test queries. | `scripts/pharmacist/`, `data/chunks/`, `eval/retrieval/` (to do), `test_set/queries.csv` (to do) | 🟡 drug corpus rebuilt, embedding + eval pending |
| 5 | Multi-agent architecture | Pharmacist agent and Lab agent choose their own tools; Reader, Router, Safety, Writer are fixed steps. Why: steps never change, only the knowledge lookup needs autonomy. | master plan §4, `workflows/SW_*.json` | 🟡 |
| 6 | Multimodality | Image/PDF in (Gemini vision Reader), speech out (Gemini TTS). Tesseract OCR baseline loses critical potassium → justifies the vision model. | `report/05_multimodality.md`, `eval/extraction/` | ✅ (Person 2) |
| 7 | Live demo and evaluation | Full run in Telegram; numbers: extraction accuracy, router tests, retrieval Hit@k/MRR, red-team violation rate, baseline vs our system; error handling. | `eval/*`, `scripts/test_*.js` | 🟡 |
| 8 | Conclusion and future work | Achievements, limits (handwriting, legibility unreliable, n = small), next steps. | report section 7 | ⬜ |

Legend: ✅ done · 🟡 in progress · ⬜ not started.

**Who does what (our team):** P1 medo (integration, Router, MAIN, errors) · P2 yassine (Reader, Voice) ·
P3 ons (drug RAG — being rebuilt by medo) · P4 medo (lab RAG, History) · P5 asma (prompts, Safety,
Writer) · P6 medo (test set, retrieval evaluation, baseline, report).

---

## 2. The process, step by step

Order of work = order of the pipeline (master plan §7): Reader → Router → Pharmacist → Lab → Safety → Writer
→ Voice. Each teammate branch is reviewed, tested, fixed if needed, merged into `main`, pushed. When the
pipeline needs a piece only you own (P1, P4, P6), we stop merging and build it.

| Step | What | Result |
| --- | --- | --- |
| 1 | Clone repo, inspect all branches | 4 branches to merge (`p2-reader`, `ons-feature`, `p4-lab-rag` partial P4, `p5-prompts-safety`); no P6 branch (P6 is yours). |
| 2 | **Merge `p2-reader`** (P2: Reader + Voice + 3 test documents) | Found and fixed 2 bugs before merging (below). Re-ran the scorer: **97.2 % field accuracy clean** reproduced. Merged + pushed. |
| 3 | **Build `SW_Router`** (P1) | Rules in code, 25 tests, runs in real n8n 2.43.7. Added self-consistency check. Merged + pushed. |
| 4 | **Merge `ons-feature`** (P3) as-is | Kept for history; found it unusable (below). |
| 5 | **Rebuild P3 drug corpus** (in progress, branch `p3-pharmacist`) | 59 correct labels, 7 patient sections, 188 brand/alias names, 1,377 chunks (A) and 1,508 chunks (B). Next: embed into Qdrant, `SW_Pharmacist` workflow, tests. |
| 6 | P4 Lab + History (start from `p4-lab-rag`) | ⬜ |
| 7 | P6 test set (to 20 docs), 40 queries, retrieval evaluation | ⬜ |
| 8 | Merge `p5-prompts-safety` (Safety + Writer) | ⬜ |
| 9 | P1 `MAIN` + error handler, end-to-end tests, then P6 baseline + report | ⬜ |

### Details and why

**Step 2 — fixes made while merging P2**
- *Reader parser crashed on real lab reports.* Gemini copies a table cell that wraps over two lines
  ("Glucose,⏎fasting") as a real line break inside the JSON text; `JSON.parse` refuses that. Fix: turn
  line breaks into spaces before parsing (safe: in JSON they are only whitespace). Evidence: the committed
  raw output `eval/extraction/runs/v2/LAB-001.json` could not be parsed before the fix.
- *Scorer could not run on Windows* and never matched `RX-001_blur.json` to its ground truth. Fixed;
  now the blurred results are scored against the clean document's truth, as the docs say.

**Step 3 — Router decisions (you must defend these)**
- *Why no LLM in the Router?* The master plan forbids letting the LLM decide reject/confirm. The
  prescription-vs-lab classification already comes from an LLM: the Reader looked at the image. A second
  text-only LLM would see less than the Reader and cost one more call per run.
- *Self-consistency.* Person 2 found a blurred photo where potassium **6.8 (critical) was read as 5.3**
  with confidence 0.75 — every rule lets it through. Fix: MAIN reads the image twice; if the two reads
  disagree on any value, the Router answers `confirm` (ask the patient). Tested: the blurred read vs the
  clean read → `confirm` on potassium, hemoglobin, platelets. Limit: n = 1, and we have not yet measured
  whether two reads of the *same* blurred photo disagree.
- *Legibility is not trusted for safety.* Person 2 measured 0.98 legibility on a call with **no image**
  (the Reader invented a urinalysis). So MAIN must check in code that a photo/PDF is attached.
- *n8n 2.x only runs published sub-workflows* — learned by running it; recorded in `contracts/README.md`.

**Step 4–5 — why P3 was rebuilt**
The first version fetched the **wrong labels**: "metformin" was a sitagliptin + metformin combination,
"lisinopril" was lisinopril + hydrochlorothiazide, "amoxicillin" was Augmentin. All vectors were the same
dummy numbers, so there was no real semantic search, and chunking A vs B could not be compared.
The rebuild:
- *Exact generic name query* (`openfda.generic_name.exact`), newest label, **oral first** (the first try
  returned IV-injection labels for acetaminophen and pantoprazole), **adult products only** (the first OTC
  acetaminophen was a children's syrup). Inhalers, nasal sprays and insulin keep their real route.
- *7 patient-facing sections* with the names from `data/README.md`; pharmacology and clinical studies are
  dropped (not useful for patients, and they would dilute retrieval).
- *Alias table* (188 names): brands from openFDA, short names (`metformin` → `metformin hydrochloride`), and
  common Tunisian/French brands by hand (Doliprane, Augmentin, Glucophage, Ventolin…). A name that points
  to two drugs is dropped ("Acid Reducer").
- *Chunks:* A = 1,377, B = 1,508 (`data/chunks/counts.json`). Same embedding model for both and for queries.

---

## 3. Explanations (for the Q&A)

- **Contract** — the exact JSON shape one piece hands to the next (A = Reader output, R = Router,
  B = Pharmacist, C = Lab, S1/S2 = Safety, W = Writer). Fixed so each person can work alone with fake
  ("stub") data and the pieces still fit.
- **Stub** — a fake sub-workflow returning the example JSON. The whole bot runs from day one; each real
  piece replaces its stub.
- **RAG** — before the model answers, we search our own documents (FDA labels, MedlinePlus pages) and
  give it only those passages. It must answer from them, so it does not invent drug facts.
- **Embedding** — a list of numbers representing the meaning of a text. Similar meaning → close numbers.
  Qdrant stores them and finds the closest chunks to a question. Indexing and questions must use the
  **same** model, or the numbers are not comparable.
- **Chunking A vs B** — A cuts the label every 1,500 characters (simple, may mix two topics). B cuts by
  label section and writes "Drug: X | Section: Y" on top (each chunk = one topic, easy to filter). We
  measure which retrieves better instead of guessing.
- **Agent vs workflow** — a workflow always runs the same steps; an agent decides which tool to call.
  Only the Pharmacist and Lab need that (search our database, or fall back to openFDA). Everything that
  must be reliable (routing, critical values, units) is code.
- **Self-consistency** — ask the same question twice independently; if the answers differ, the answer is
  not reliable. We use it on the Reader's values.
- **Why code for critical values / units / reject-confirm** — numbers and safety rules must give the same
  answer every time; an LLM may not.

---

## 4. Open questions for the team (contract freeze)

From Person 2 (18 Oct). Recommendation in brackets — decide together, then update `contracts/`:
1. Dose verbatim or expanded? *(verbatim — the safety rule compares it with what the doctor wrote)*
2. Where does PRN go? *(keep in `frequency`, e.g. "BID PRN"; the Pharmacist code expands it to "as needed")*
3. No field for "with meals" / "before breakfast". *(add `instructions: string|null` per drug — it matters clinically)*
4. Unit spelling varies (k/mm³ vs 10^3/mm3). *(normalise in code; already done in the Router, P4 will do it in the Lab code)*
