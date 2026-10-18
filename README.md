# MediExplain

Owner: medo (Person 1). Who owns every file: [OWNERS.md](OWNERS.md).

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
Left: the retrieval and extraction measurements (waiting for the daily Gemini quota), the live Telegram test, the report and the slides.

## Read in this order

| You want to… | Open |
| --- | --- |
| **know what you have to do now** | [docs/12_What_Each_Person_Does_Now.md](docs/12_What_Each_Person_Does_Now.md) |
| install, run and test it, step by step | [SETUP.md](SETUP.md) |
| click through the tests and see what must appear | [docs/09_Manual_Test_Guide.md](docs/09_Manual_Test_Guide.md) |
| understand how the pieces fit, and the rules learned from real failures | [docs/10_Team_Integration_Guide.md](docs/10_Team_Integration_Guide.md) |
| the project log: what was done, why, the numbers, the presentation map | [docs/08_Project_Guide_and_Progress.md](docs/08_Project_Guide_and_Progress.md) |
| what was changed in whose work, and why | [docs/11_Changes_To_Team_Work.md](docs/11_Changes_To_Team_Work.md) |
| the original plan and each person's background file | [docs/07](docs/07_MASTER_PLAN_All_Members.md), `docs/01` … `docs/06` |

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
| `prompts/` | One card per prompt (failure → fix → measured result) + `LIBRARY.md` |
| `data/` | Drug and lab tables and corpora. **Read `data/README.md`** (names every file must share) |
| `test_set/` | Synthetic documents, ground truth, dev/test split, 40 retrieval queries, red-team set |
| `eval/` | Measurements and saved runs: extraction, pharmacist, lab, safety, main, retrieval |
| `scripts/` | Builders (they generate the workflow JSON from the code and prompt files), tests, setup tools (`scripts/dev/`) |
| `sql/` | Database setup and migrations |
| `report/` | The report (only the multimodality section so far) |
| `backups/` | Qdrant snapshots (**not in git**; ask medo) |

## Rules

1. Edit only your own files (OWNERS.md). One Git branch per person (`p2-…`, `p3-…`); medo merges, one at a time.
2. No real patient data, ever. No secrets in Git: `.env` is ignored, keys live in n8n credentials.
3. A contract changes only with the whole team.
4. Run `python scripts/check_data.py` and the tests (SETUP.md §7) before every push.
5. Every number in a document comes from a run that was really made.
