# What each person does now

Owner: medo (Person 1). Written 2026-10-19. The build is finished and merged on `main`; what is left is **checking, measuring
and presenting**. This file replaces the week-by-week "tasks in order" in `docs/01` to `docs/06` (those files stay as
background: the "Questions the jury may ask you" at the end of each one are still the best preparation for the Q&A).

**Why this matters:** every member presents and the jury asks **any** member about **any** part (15–20 min + 10 min of questions).
Knowing your own piece and where the evidence is matters more than any extra code.

---

## Part A — everyone: be able to run it and show it (about 1 hour, once)

| Step | What to do | You must see |
| --- | --- | --- |
| 1 | `git clone` / `git pull` the repo, branch `main` | `SETUP.md` and `docs/12…` exist |
| 2 | Install Docker Desktop, Python 3.10+, Node 20+ (`SETUP.md` §1) | — |
| 3 | `copy .env.example .env`, fill it in with **your own** Gemini key (`SETUP.md` §3). Never commit it, never paste it in a chat | `docker compose config --quiet` prints nothing |
| 4 | `docker compose up -d` (`SETUP.md` §4) | 3 containers running |
| 5 | Open n8n, create the owner account, then `python scripts/dev/n8n_local_setup.py` (`SETUP.md` §5) | about 32 workflows |
| 6 | Get the Qdrant snapshots from medo (3 files, about 100 MB, `backups/qdrant/`), then `python scripts/dev/qdrant_snapshot.py restore drugs_sections` (and `lab_guides`, `drugs_fixed`) — `SETUP.md` §6A. This costs **no** Gemini quota | `restored … 1508 / 171 / 1377 points` |
| 7 | Run the automatic tests (`SETUP.md` §7 — 14 commands, no internet needed) | every line ends in `passed` / `OK` |
| 8 | Do the manual test of **your own piece** (`docs/09`, table in Part B) and look at the execution in n8n | what `docs/09` says |

If step 6 or 7 fails, `SETUP.md` §11 (troubleshooting) has the usual causes. If it is still red: screenshot of the node **and** its
error text to medo (never `.env`).

**Free-tier limits you will hit** (measured; `docs/10` §6): `gemini-3.8-flash` (the Reader) 20 requests/day/key, `gemini-3.5-flash-lite`
15/minute, embeddings 1,000/day/key. A full document run costs 5–10 requests. Do not run the same expensive workflow in a loop.

---

## Part B — what each person does now

Priority 1 = needed for the presentation. Priority 2 = only if you have time.

### yassine — Person 2: Reader and Voice (multimodality)

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Read what changed in your files: 3 small fixes at merge and 4 more found inside the bot (the Reader read a fixed file from disk, the Voice spoke one fixed sentence, Reader prompt v3 for lab reports) | `docs/11` §1 and §1b, `prompts/READER.md` |
| 1 | Run the Reader by hand on `RX-001.png` and `LAB-001.png` and read the output in n8n | `docs/09` §5d, `python eval/extraction/score_extraction.py eval/extraction/runs/v2 test_set/ground_truth` → 97.2 % |
| 1 | Prepare your 3 minutes: image/PDF in, speech out, why a vision model instead of Tesseract (the OCR baseline loses the critical potassium), the blurred-photo finding | `report/05_multimodality.md`, `eval/extraction/` |
| 2 | The voice note arrives as a WAV through `sendAudio`; Telegram may show it as a file instead of a voice bubble. Find out and, if you can, produce OGG/Opus | `workflows/SW_Voice.json`, `MAIN_MediExplain.json` |
| 2 | Handwriting examples for the "bad photo" set (medo measures the Reader on all the test documents once the daily quota resets) | `test_set/documents/bad_photos/` |

### ons — Person 3: drug RAG and Pharmacist

Your branch was replaced by a rebuild (the first version fetched the wrong labels): read `docs/11` §2 first so you can say why.

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Read the rebuilt Pharmacist and be able to explain every step: 59 labels, 7 sections, 188 aliases, chunking A (1,377) vs B (1,508), two tools, interactions in code | `docs/08` step 5, `scripts/pharmacist/`, `prompts/PHARMACIST.md` |
| 1 | Run `node scripts/pharmacist/test_pharmacist.js` (37 tests) and the manual Tests B and C | `docs/09` §4–5 |
| 1 | Check the 31 drug queries in `test_set/queries.csv` (every row except type `lab`: direct, patient_wording, brand_name, interaction, vague, out_of_corpus): is the "correct drug + section" really the best answer? Tell medo any you disagree with **before** the retrieval numbers are run | `test_set/queries.csv`, `scripts/p6/make_queries.py` |
| 1 | When the retrieval numbers exist (medo, after the quota reset): write the 5 sentences that explain them (A vs B, filter vs no filter, why a brand name or a vague query fails) | `eval/retrieval/` |
| 2 | Report section "RAG: corpus, chunking, retrieval, evaluation" (with the lab teammate) | `report/` |

### asma — Person 4 (lab) and Person 5 (prompts, safety, Writer)

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Read how your two designs became workflows: Safety + Writer (`docs/08` step 8b, `docs/11` §4) and Lab + History (`docs/08` step 9, `docs/11` §3) | — |
| 1 | Run `node scripts/safety/test_safety_writer.js` (61), `node scripts/lab/test_sw_lab.js` (44), `node scripts/lab/test_lab_rules.js` (18); manual Tests D and E | `docs/09` §5b, §5c |
| 1 | Be ready for the prompt section: every card in `prompts/` has failure → fix → measured result; check `prompts/LIBRARY.md` says the same | `prompts/LIBRARY.md` |
| 1 | **Open item — Writer v8:** prescriptions with 3–4 medicines give 178–240 words (target about 180). Shorten without cutting the "call your doctor" sentence; re-run `python scripts/safety/run_eval.py pipeline_v7` style evaluation and add the numbers to `prompts/WRITER.md` | `prompts/WRITER.md`, `eval/safety/README.md` |
| 2 | Red-team: run the caption cases (RT02, RT03, RT10–RT15, RT18–RT20) through the bot once it is live | `test_set/redteam.csv`, `docs/10` §7 |
| 2 | Report sections "Prompt engineering" and "Safety, privacy and limits" | `report/` |

### lotussiem — test documents and evaluation (branch `p6-evaluation`)

Your documents and the ground truth are imported (not merged: the branch is older than `main`). Read `docs/11` §3b and §3c.

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Check the conversion of your 20 documents: open 3 pictures in `test_set/documents/` next to `test_set/ground_truth/<ID>.json`; tell medo if a value or a flag is wrong | `test_set/documents/README.md` |
| 1 | The 5 "smoke" documents were not imported (they carry "Expected output" text inside): cut that part, so they can be rendered | `scripts/p6/import_testset.py` |
| 2 | Report sections "Use case and scope" and "Conclusion and future work" | `report/` |

### medo — Person 1 (and 4, 6): integration, evaluation, report

| Pri | Task | Status |
| --- | --- | --- |
| 1 | Retrieval evaluation (40 queries, A vs B, baseline vs system) | **waiting for the daily Gemini quota (about 00:00 UTC)**, then `python eval/retrieval/run_retrieval.py run1` and `score_retrieval.py` |
| 1 | Reader through n8n on the test documents (about 1 request per document) | waits for the same quota |
| 1 | Live Telegram round trip (`SETUP.md` §8b, `docs/09` §5d) | needs a person with Telegram |
| 1 | Revoke the exposed Telegram token in @BotFather, put the new one in `.env`, run `n8n_local_setup.py` | not done |
| 1 | "One big prompt" baseline (`eval/baseline/` is empty) and the baseline-vs-system table | not built |
| 1 | Report (`report/` holds only `05_multimodality.md`), demo script, slides, backup video | not written |
| 2 | Local Ollama models as a backup when Google's quota is full | waits for the downloaded models |

---

## Part C — before the presentation (all together)

1. **One dry run of the demo** (`docs/07` §13 has the time table): `/start`, `RX-001.png`, `LAB-001.pdf`, `/remember`, `/delete`. Open the n8n execution and follow the nodes.
2. **Each member explains their piece for 3 minutes to the others**, then answers 3 questions from the end of their `docs/0N` file.
3. **Quota on the demo day:** the Reader allows 20 requests/day/key and a lab report uses 2 (it is read twice). Do not run the evaluations on the morning of the demo; keep one key unused for it.
4. **Backup:** a recorded run and screenshots of the n8n executions, in case the network or Google fails.
5. `python scripts/check_data.py` and all tests green, `.env` not in git, the Telegram token revoked and replaced.

## Where is what (one line each)

| I want to… | Open |
| --- | --- |
| install and run | `SETUP.md` |
| click through the tests and see what must appear | `docs/09_Manual_Test_Guide.md` |
| understand how the pieces fit and the rules learned from real failures | `docs/10_Team_Integration_Guide.md` |
| know what was done, why, and the numbers (the story for the Q&A) | `docs/08_Project_Guide_and_Progress.md` |
| know what was changed in my work and why | `docs/11_Changes_To_Team_Work.md` |
| the exact JSON each piece takes and returns | `contracts/README.md` |
| the shared names (drugs, tests, sections, columns) | `data/README.md` |
| who owns which file | `OWNERS.md` |
