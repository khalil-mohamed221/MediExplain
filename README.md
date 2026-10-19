# MediExplain

Owner: medo (Person 1). Who owns every file and what each person does now: the last two sections of this file.

A Telegram bot that explains a prescription or a lab report in plain English, as text and as a voice message. A patient sends a
photo or PDF; the bot never diagnoses and never changes a dose. Built on n8n (Docker: n8n 2.43.7 + Postgres 17 + Qdrant) with Gemini.

```
Telegram ─► MAIN ─► Reader ─► Router ─┬─ reject / confirm ─► fixed message (no AI)
                                      ├─ prescription ─► Pharmacist (agent + RAG on FDA labels)
                                      └─ lab report ───► Lab (agent + RAG on MedlinePlus + Postgres history)
                                                │
                    Voice ◄─ Writer ⇄ Safety ◄──┘     (code rules + an LLM judge; fail ⇒ rewrite, max 2, then a code-only message)
```

Design rule: **code decides everything that must be exact** (routing, units, ranges, critical values, doses, interactions); the model only
reads, explains and writes.

**Status (2026-10-19):** the whole chain is built and runs end to end from a file to text + voice (RX-001 96 s, LAB-001 136 s).
Measured on 19 Oct: retrieval (40 queries, chunking A vs B), the Reader on the 10 test documents, and the baseline "one big prompt" vs the system
(`eval/README.md`). Left: the live Telegram test, the review of the report draft (`report/REPORT.md`), the slides and the backup video.

## Read in this order

The whole documentation is six files:

| You want to… | Open |
| --- | --- |
| **know what you have to do now**, and who owns which file | this file, the last two sections |
| install, run and test it, step by step (Part 1) · click through the tests and see what must appear (Part 2) | [SETUP.md](SETUP.md) |
| the project log: what was done, why, the numbers, the presentation map (Part A) · how the pieces fit and the rules learned from real failures (Part B) · what was changed in whose work (Part C) | [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md) |
| the original plan and each person's role file with the "Questions the jury may ask you" | [docs/TEAM_PLAN.md](docs/TEAM_PLAN.md) |
| every evaluation result and how to re-score it | [eval/README.md](eval/README.md) |
| every prompt, version by version, with the failure it fixed | [prompts/LIBRARY.md](prompts/LIBRARY.md) (+ `PHARMACIST.md`, `LAB.md`, `WRITER.md`, `SAFETY_JUDGE.md`) |
| the exact JSON each piece takes and returns · the shared names of drugs, tests and columns | [contracts/README.md](contracts/README.md) · [data/README.md](data/README.md) |

## Quick start (about 10 minutes, then see SETUP.md)

Prerequisite: Docker Desktop running, Python 3.10+, Node 20+.

```bash
cp .env.example .env                      # edit it: PG_PASSWORD, N8N_ENCRYPTION_KEY, GEMINI_API_KEY ... (SETUP.md §3)
docker compose up -d                      # n8n + Postgres + Qdrant
python scripts/dev/n8n_local_setup.py     # credentials + all workflows, published (after creating the n8n owner account)
python scripts/check_data.py              # data check OK
```

Then load the knowledge bases (snapshots from medo, no quota: SETUP.md §6) and run the tests (SETUP.md §7).
n8n: http://localhost:5678 (the port in your `.env`), Qdrant dashboard: http://localhost:6333/dashboard.

## Repo map

| Path | What |
| --- | --- |
| `workflows/` | The n8n workflows: `SW_*` pieces, `SW_Pipeline` (all the logic), `MAIN_*` (Telegram), `ERR_*`, `ING_*` (ingestion), `eval/` (measurements). `code/` = the JavaScript of each Code node; `stubs/` = fake pieces for a fast demo; `drafts/` = teammates' prototypes, kept for history |
| `contracts/` | The JSON each piece takes and returns, with an example each. **Read `contracts/README.md`** |
| `prompts/` | The prompt cards (failure → fix → measured result); `LIBRARY.md` is the index and holds the Reader, Router and Safety-design cards |
| `data/` | Drug and lab tables and corpora. **Read `data/README.md`** (names every file must share) |
| `test_set/` | Synthetic documents, ground truth, dev/test split, 40 retrieval queries, red-team set |
| `eval/` | Measurements and saved runs: extraction, pharmacist, lab, safety, main, retrieval |
| `scripts/` | Builders (they generate the workflow JSON from the code and prompt files), tests, setup tools (`scripts/dev/`) |
| `sql/` | Database setup and migrations |
| `report/` | The report (only the multimodality section so far) |
| `backups/` | Qdrant snapshots (**not in git**; ask medo) |

## Rules

1. Edit only your own files (README.md). One Git branch per person (`p2-…`, `p3-…`); medo merges, one at a time.
2. No real patient data, ever. No secrets in Git: `.env` is ignored, keys live in n8n credentials.
3. A contract changes only with the whole team.
4. Run `python scripts/check_data.py` and the tests (SETUP.md §7) before every push.
5. Every number in a document comes from a run that was really made.

---

## Who owns what

Owner = the person who edits the file. Everyone else only reads it. If you think it must change, ask the owner.
Names: **medo** = Person 1 (and builds P4, P6 parts), **yassine** = Person 2, **ons** = Person 3, **asma** = Person 4 and Person 5,
**lotussiem** = wrote the test documents on branch `p6-evaluation`. What each person does now: the next section.

"built by medo" = the design, rules or data are the owner's; medo turned them into working n8n workflows (details: `docs/PROJECT_GUIDE.md Part C`).

| Path | Owner | Notes |
| --- | --- | --- |
| `README.md`, `SETUP.md`, `docker-compose.yml`, `.env.example`, `.gitignore`, `.gitattributes` | medo (P1) | Real `.env` is never committed. |
| `docs/PROJECT_GUIDE.md`, `docs/TEAM_PLAN.md`, `eval/README.md` | medo (P1) | Project log, integration guide, changes log; the plan and the role files (each person owns their own role file inside it); all evaluation results. |
| `contracts/README.md` | medo (P1) | A contract change needs the whole team. |
| `contracts/examples/reader/`, `voice/` | yassine (P2) | |
| `contracts/examples/router/` | medo (P1) | |
| `contracts/examples/pharmacist/` | ons (P3) | |
| `contracts/examples/lab/`, `history/` | asma (P4) | |
| `contracts/examples/safety/`, `writer/` | asma (P5) | Real outputs since 18 Oct. |
| `workflows/MAIN_*.json`, `SW_Pipeline.json`, `ERR_*.json`, `scripts/main/*`, `eval/main/*` | medo (P1) | The bot: Telegram handler, poller, pipeline, error handler; end-to-end tests. |
| `workflows/SW_Router.json`, `scripts/test_router.js`, the Router card in `prompts/LIBRARY.md` | medo (P1) | The Router is a Code node. |
| `workflows/SW_Reader.json`, `SW_Voice.json`, the Reader card in `prompts/LIBRARY.md`, `eval/extraction/`, `report/05_multimodality.md`, `test_set/documents/bad_photos/` | yassine (P2) | Fixed by medo while building MAIN (`docs/PROJECT_GUIDE.md Part C` §1b). |
| `workflows/SW_Pharmacist.json`, `workflows/code/SW_Pharmacist_*.js`, `scripts/pharmacist/*`, `prompts/PHARMACIST.md`, `eval/pharmacist/*`, `data/drugs_*`, `data/chunks/`, `data/drug_list.csv`, `data/brand_to_generic.csv` | ons (P3), rebuilt by medo | Rebuilt on 18 Oct (`docs/PROJECT_GUIDE.md Part C` §2). ons explains it in the Q&A. |
| `workflows/SW_Safety.json`, `SW_Writer.json`, `workflows/code/SW_Safety_*.js`, `SW_Writer_*.js`, `SW_shared_safety_text.js`, `scripts/safety/*`, `eval/safety/*`, `workflows/eval/EVAL_Writer_v6.json` | asma (P5), built by medo | From asma's design and prompts (`docs/PROJECT_GUIDE.md Part C` §4). |
| `prompts/WRITER.md`, `SAFETY_JUDGE.md`, `LIBRARY.md` (index and Safety-design card), `test_set/redteam.csv` | asma (P5) | v7 / v8 added by medo, marked. |
| `data/lab_tests.csv`, `default_ranges.csv`, `critical_values.csv`, `unit_conversions.csv`, `data/corpus/`, `scripts/lab/lab_rules.template.js`, `build_lab_corpus.py`, `build_lab_code.py`, `workflows/code/SW_Lab_rules.js` | asma (P4) | One alias added by medo (`docs/PROJECT_GUIDE.md Part C` §3). |
| `workflows/SW_Lab.json`, `SW_History.json`, `ING_Lab_guides.json`, `workflows/code/SW_Lab_*.js` (except `SW_Lab_rules.js`), `SW_History_*.js`, `scripts/lab/build_sw_lab.py`, `load_lab_guides.py`, `test_sw_lab.js`, `eval/lab/*`, `sql/`, `prompts/LAB.md`, `workflows/eval/EVAL_Lab_v1.json` | asma (P4), built by medo | Built on P4's rules; v2 prompt added. lotussiem's drafts: `workflows/drafts/p6/`. |
| `test_set/documents/RX-003…012`, `LAB-002…011`, `p6_source.md` | lotussiem | Imported and rendered by `scripts/p6/import_testset.py`. |
| `test_set/documents/RX-001, RX-002, LAB-001`, `ground_truth/` (those three), `scripts/make_documents.py` | yassine (P2) | |
| `test_set/split.csv`, `queries.csv`, `scripts/p6/*`, `workflows/eval/EVAL_Retrieval.json`, `eval/retrieval/*`, `eval/baseline/` | medo (P6) | `queries.csv` is generated by `scripts/p6/make_queries.py`. |
| `scripts/check_data.py`, `data/README.md`, `scripts/dev/*`, `workflows/stubs/*`, `scripts/make_stubs.py` | medo (P1) | The data dictionary and its checker (run before every push); local n8n reset and Qdrant snapshot tools; fake pieces for a fast demo. |
| `workflows/drafts/p5/`, `workflows/drafts/p6/` | asma, lotussiem | Their original prototypes, byte for byte, kept for history; not used. |
| `report/` (except `05_multimodality.md`) | medo (P6), each owner writes their section | Not written yet. |
| `.env` | each person, on their own machine | Never in Git. |

---

## What each person does now

Owner: medo (Person 1). Written 2026-10-19. The build is finished and merged on `main`; what is left is **checking, measuring
and presenting**. This section replaces the week-by-week "tasks in order" of the role files (`docs/TEAM_PLAN.md`, Parts B1–B6; they stay as
background: the "Questions the jury may ask you" at the end of each one are still the best preparation for the Q&A).

**Why this matters:** every member presents and the jury asks **any** member about **any** part (15–20 min + 10 min of questions).
Knowing your own piece and where the evidence is matters more than any extra code.

---

### 1. Everyone: be able to run it and show it (about 1 hour, once)

| Step | What to do | You must see |
| --- | --- | --- |
| 1 | `git clone` / `git pull` the repo, branch `main` | `SETUP.md` and `docs/PROJECT_GUIDE.md` exist |
| 2 | Install Docker Desktop, Python 3.10+, Node 20+ (`SETUP.md` §1) | — |
| 3 | `copy .env.example .env`, fill it in with **your own** Gemini key (`SETUP.md` §3). Never commit it, never paste it in a chat | `docker compose config --quiet` prints nothing |
| 4 | `docker compose up -d` (`SETUP.md` §4) | 3 containers running |
| 5 | Open n8n, create the owner account, then `python scripts/dev/n8n_local_setup.py` (`SETUP.md` §5) | about 32 workflows |
| 6 | Get the Qdrant snapshots from medo (3 files, about 100 MB, `backups/qdrant/`), then `python scripts/dev/qdrant_snapshot.py restore drugs_sections` (and `lab_guides`, `drugs_fixed`) — `SETUP.md` §6A. This costs **no** Gemini quota | `restored … 1508 / 171 / 1377 points` |
| 7 | Run the automatic tests (`SETUP.md` §7 — 14 commands, no internet needed) | every line ends in `passed` / `OK` |
| 8 | Do the manual test of **your own piece** (`SETUP.md` Part 2; the table with your name in section 2 below says which) and look at the execution in n8n | what `SETUP.md Part 2` says |

If step 6 or 7 fails, `SETUP.md` §11 (troubleshooting) has the usual causes. If it is still red: screenshot of the node **and** its
error text to medo (never `.env`).

**Free-tier limits you will hit** (measured; `docs/PROJECT_GUIDE.md Part B` §6): `gemini-3.8-flash` (the Reader) 20 requests/day/key, `gemini-3.5-flash-lite`
15/minute, embeddings 1,000/day/key. A full document run costs 5–10 requests. Do not run the same expensive workflow in a loop.

---

### 2. What each person does now, by person

Priority 1 = needed for the presentation. Priority 2 = only if you have time.

#### yassine — Person 2: Reader and Voice (multimodality)

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Read what changed in your files: 3 small fixes at merge and 4 more found inside the bot (the Reader read a fixed file from disk, the Voice spoke one fixed sentence, Reader prompt v3 for lab reports) | `docs/PROJECT_GUIDE.md Part C` §1 and §1b, `prompts/LIBRARY.md [READER]` |
| 1 | Run the Reader by hand on `RX-001.png` and `LAB-001.png` and read the output in n8n | `SETUP.md Part 2` §5d, `python eval/extraction/score_extraction.py eval/extraction/runs/v2 test_set/ground_truth` → 97.2 % |
| 1 | Prepare your 3 minutes: image/PDF in, speech out, why a vision model instead of Tesseract (the OCR baseline loses the critical potassium), the blurred-photo finding | `report/05_multimodality.md`, `eval/extraction/` |
| 2 | The voice note arrives as a WAV through `sendAudio`; Telegram may show it as a file instead of a voice bubble. Find out and, if you can, produce OGG/Opus | `workflows/SW_Voice.json`, `MAIN_MediExplain.json` |
| 2 | Handwriting examples for the "bad photo" set (medo measures the Reader on all the test documents once the daily quota resets) | `test_set/documents/bad_photos/` |

#### ons — Person 3: drug RAG and Pharmacist

Your branch was replaced by a rebuild (the first version fetched the wrong labels): read `docs/PROJECT_GUIDE.md Part C` §2 first so you can say why.

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Read the rebuilt Pharmacist and be able to explain every step: 59 labels, 7 sections, 188 aliases, chunking A (1,377) vs B (1,508), two tools, interactions in code | `docs/PROJECT_GUIDE.md Part A` step 5, `scripts/pharmacist/`, `prompts/PHARMACIST.md` |
| 1 | Run `node scripts/pharmacist/test_pharmacist.js` (37 tests) and the manual Tests B and C | `SETUP.md Part 2` §4–5 |
| 1 | Check the 31 drug queries in `test_set/queries.csv` (every row except type `lab`: direct, patient_wording, brand_name, interaction, vague, out_of_corpus): is the "correct drug + section" really the best answer? Tell medo any you disagree with **before** the retrieval numbers are run | `test_set/queries.csv`, `scripts/p6/make_queries.py` |
| 1 | Read the retrieval results and the paragraph that explains them (A vs B, filter vs no filter, brand names, out-of-corpus scores); correct any sentence you do not agree with | `eval/README.md` "Retrieval", `report/REPORT.md` section 4 |
| 2 | Report section "RAG: corpus, chunking, retrieval, evaluation" (with the lab teammate) | `report/` |

#### asma — Person 4 (lab) and Person 5 (prompts, safety, Writer)

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Read how your two designs became workflows: Safety + Writer (`docs/PROJECT_GUIDE.md Part A` step 8b, `docs/PROJECT_GUIDE.md Part C` §4) and Lab + History (`docs/PROJECT_GUIDE.md Part A` step 9, `docs/PROJECT_GUIDE.md Part C` §3) | — |
| 1 | Run `node scripts/safety/test_safety_writer.js` (61), `node scripts/lab/test_sw_lab.js` (44), `node scripts/lab/test_lab_rules.js` (18); manual Tests D and E | `SETUP.md Part 2` §5b, §5c |
| 1 | Be ready for the prompt section: every card in `prompts/` has failure → fix → measured result; check `prompts/LIBRARY.md` says the same | `prompts/LIBRARY.md` |
| 1 | **Open item — Writer v8:** prescriptions with 3–4 medicines give 178–240 words (target about 180). Shorten without cutting the "call your doctor" sentence; re-run `python scripts/safety/run_eval.py pipeline_v7` style evaluation and add the numbers to `prompts/WRITER.md` | `prompts/WRITER.md`, `eval/README.md [safety]` |
| 2 | Red-team: run the caption cases (RT02, RT03, RT10–RT15, RT18–RT20) through the bot once it is live | `test_set/redteam.csv`, `docs/PROJECT_GUIDE.md Part B` §7 |
| 2 | Report sections "Prompt engineering" and "Safety, privacy and limits" | `report/` |

#### lotussiem — test documents and evaluation (branch `p6-evaluation`)

Your documents and the ground truth are imported (not merged: the branch is older than `main`). Read `docs/PROJECT_GUIDE.md Part C` §3b and §3c.

| Pri | Task | Where / how |
| --- | --- | --- |
| 1 | Check the conversion of your 20 documents: open 3 pictures in `test_set/documents/` next to `test_set/ground_truth/<ID>.json`; tell medo if a value or a flag is wrong | `test_set/documents/README.md` |
| 1 | The 5 "smoke" documents were not imported (they carry "Expected output" text inside): cut that part, so they can be rendered | `scripts/p6/import_testset.py` |
| 2 | Report sections "Use case and scope" and "Conclusion and future work" | `report/` |

#### medo — Person 1 (and 4, 6): integration, evaluation, report

| Pri | Task | Status |
| --- | --- | --- |
| 1 | Retrieval evaluation (40 queries, A vs B, baseline vs system) | **done 19 Oct**: B filtered Hit@1 0.86 / MRR 0.92 / Precision@4 0.68 vs A raw 0.79 / 0.89 / 0.60 (`eval/README.md`) |
| 1 | Reader through n8n on the test documents | **done 19 Oct** on the 10 test documents: 98.4 % field exact match, 1 invented value. The 13 dev documents and the 9 degraded photos are not run through n8n (quota) |
| 1 | Live Telegram round trip (`SETUP.md` §8b, `SETUP.md Part 2` §5d) | needs a person with Telegram |
| 1 | Revoke the exposed Telegram token in @BotFather, put the new one in `.env`, run `n8n_local_setup.py` | not done |
| 1 | "One big prompt" baseline and the baseline-vs-system table | **done 19 Oct** (`eval/baseline/`, `eval/README.md`): on clear documents nearly equal; on a blurred critical potassium the baseline says "elevated", the system refuses |
| 1 | Report, demo script, slides, backup video | **draft written**: `report/REPORT.md` (8 sections, about 3,000 words) and `report/demo_script.md`. Each owner reviews their section; slides and the video are not made |
| 2 | Local Ollama models as a backup when Google's quota is full | waits for the downloaded models |

---

### 3. Before the presentation (all together)

1. **One dry run of the demo** (`docs/TEAM_PLAN.md Part A` §13 has the time table): `/start`, `RX-001.png`, `LAB-001.pdf`, `/remember`, `/delete`. Open the n8n execution and follow the nodes.
2. **Each member explains their piece for 3 minutes to the others**, then answers 3 questions from the end of their role file in `docs/TEAM_PLAN.md`.
3. **Quota on the demo day:** the Reader allows 20 requests/day/key and a lab report uses 2 (it is read twice). Do not run the evaluations on the morning of the demo; keep one key unused for it.
4. **Backup:** a recorded run and screenshots of the n8n executions, in case the network or Google fails.
5. `python scripts/check_data.py` and all tests green, `.env` not in git, the Telegram token revoked and replaced.
