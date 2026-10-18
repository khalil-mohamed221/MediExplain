# MediExplain

Owner: medo (Person 1). Who owns every file, and which files are still to be created: [OWNERS.md](OWNERS.md).

Telegram bot that explains a prescription or lab report in plain English (text + voice), built on n8n.
Pipeline: Reader -> Router -> Pharmacist | Lab -> Safety -> Writer -> Safety -> Voice.
Plans and per-person tasks are in [`docs/`](docs/) - start with `docs/07_MASTER_PLAN_All_Members.md`.

**New here?** [SETUP.md](SETUP.md) = install, run, test step by step · [docs/10_Team_Integration_Guide.md](docs/10_Team_Integration_Guide.md) = how the pieces fit and how to add yours · [docs/09_Manual_Test_Guide.md](docs/09_Manual_Test_Guide.md) = what to click and what you must see · [docs/11_Changes_To_Team_Work.md](docs/11_Changes_To_Team_Work.md) = what was changed in whose work, and why · [docs/08_Project_Guide_and_Progress.md](docs/08_Project_Guide_and_Progress.md) = project log and presentation map.

## Quick start (about 10 minutes)

Prerequisite: Docker Desktop running.

```bash
cp .env.example .env          # then edit .env: set PG_PASSWORD and N8N_ENCRYPTION_KEY
docker compose up -d          # n8n + Postgres + Qdrant
```

- n8n: http://localhost:5678 (create the owner account on first visit)
- Qdrant dashboard: http://localhost:6333/dashboard
- Postgres creates database `mediexplain` with the 4 tables on the **first** start only
  (`sql/init/01_mediexplain.sql`). To re-run it: `docker compose down -v` (this deletes all data).

### Load the 7 stub sub-workflows

```bash
docker compose exec n8n n8n import:workflow --separate --input=/home/node/workflows/stubs
```
Windows Git Bash rewrites `/home/...` paths. Prefix the command with `MSYS_NO_PATHCONV=1`, or use PowerShell.

Or in the UI: Workflows -> Import from file -> pick each `workflows/stubs/*.json`.

Export your own workflow (every Friday): open it -> `...` -> Download -> save in `workflows/`.

## Who starts what - nobody waits

The stubs mean the whole system "works" with fake data from day one. Each owner builds the real piece
**alone, with pinned data**, then asks Person 1 to swap it in.

| Person | Start now with | Test against | Blocked by |
| --- | --- | --- | --- |
| P1 (medo) | Telegram bot, `MAIN`, tunnel/public URL | stubs | nothing |
| P2 (yassine) | Gemini key; Reader on 3 sample docs | `contracts/examples/reader/` | nothing |
| P3 (ons) | `data/drug_list.csv`; try openFDA queries | `contracts/examples/pharmacist/` | nothing |
| P4 | `data/lab_tests.csv`, default ranges | `contracts/examples/lab/` | nothing |
| P5 (asma, also P4) | `prompts/LIBRARY.md` cards; safety rules R1-R8 | `contracts/examples/safety/`, `writer/` | nothing |
| P6 | 20 synthetic documents + ground truth | - | needs P3/P4 lists (mid week 1) |

## Repo map

| Path | What |
| --- | --- |
| `contracts/` | Frozen JSON contracts + example input/output per piece. **Read `contracts/README.md`.** |
| `workflows/` | Exported n8n workflows. `workflows/stubs/` = the 7 fake sub-workflows. |
| `scripts/make_stubs.py` | Regenerates the stubs from the contract examples. |
| `prompts/` | One `.md` per prompt + `LIBRARY.md` index. |
| `data/` | CSV tables (drug list, lab tests, ranges, critical values). Headers only for now. **Read `data/README.md` first** (names and units every file must share), and run `python scripts/check_data.py` before pushing. |
| `test_set/` | Synthetic documents, ground truth, dev/test split, queries, red-team set. |
| `eval/` | Retrieval, extraction, safety and baseline results. |
| `sql/init/` | Database setup, run automatically on first start. |
| `report/` | Final report and demo script. |

## Rules (full list: master plan section 3)

1. Edit only your own sub-workflow. Only Person 1 edits `MAIN`.
2. No real patient data, ever. No secrets in Git (`.env` is ignored; keys go in n8n credentials).
3. Contracts change only with the whole team.
4. One Git branch per person (`p2-reader`, `p3-pharmacist`, ...). Person 1 merges on Fridays.

## Status

- [x] Repo skeleton, docker-compose (n8n 2.43.7, Postgres 17, Qdrant), DB tables, contracts, 7 stubs
- [ ] Telegram bot + `MAIN` workflow (Person 1 - needs the bot token and a public HTTPS URL)
- [ ] Team meeting: freeze the contracts
