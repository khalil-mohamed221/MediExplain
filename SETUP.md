# SETUP — install, run and test MediExplain

Owner: medo (Person 1). Written 2026-10-18 from a real setup on Windows 11. Every command below was run.
Something not working? Section 11. Short version of the project: [docs/10_Team_Integration_Guide.md](docs/10_Team_Integration_Guide.md).

## 1. What you need

| Tool | Version | Why |
| --- | --- | --- |
| Docker Desktop (with `docker compose`) | recent | runs n8n, Postgres and Qdrant |
| Python | 3.10 or newer | data scripts. **Only the standard library** — no `pip install` needed |
| Node.js | 20 or newer (tested on 24) | the automatic tests of the Code nodes |
| Git | any | clone, branch |
| A Gemini API key | free | reading images, explaining, embeddings ([aistudio.google.com](https://aistudio.google.com)) |
| An openFDA API key (optional) | free | more downloads per day ([open.fda.gov/apis/authentication](https://open.fda.gov/apis/authentication/)) |
| Ollama (optional) | any | local models as a backup when Google's free tier is full |

Free tier = separate quotas **per Google project**. If you can, create 2–3 keys in different projects and put them
all in `.env` (section 3): the scripts and `n8n_local_setup.py` use them all.

## 2. Get the code

```powershell
git clone https://github.com/khalil-mohamed221/MediExplain.git
cd MediExplain
```

## 3. Fill in `.env`

```powershell
copy .env.example .env      # Git Bash / Linux / Mac: cp .env.example .env
```

Open `.env` in an editor and fill in. **`.env` is git-ignored: never commit it, never paste it in a chat.**

| Variable | What to put |
| --- | --- |
| `PG_USER`, `PG_PASSWORD` | any user name and a password (Postgres inside Docker) |
| `N8N_ENCRYPTION_KEY` | a long random string (`python -c "import secrets;print(secrets.token_hex(24))"`). **Keep the same one forever** — n8n encrypts credentials with it |
| `WEBHOOK_URL` | `http://localhost:5678/` for local work (the public address only matters for Telegram) |
| `N8N_PORT`, `QDRANT_PORT` | the ports on **your** machine. Defaults 5678 / 6333. If another program uses them (error "port is already allocated") choose others, e.g. 5679 / 6334 |
| `GEMINI_API_KEY`, `GEMINI_API_KEY2` ... `GEMINI_API_KEY4` | your Gemini key(s). Only the first is required; the setup creates one credential per key. Reader = key 4, Voice and Writer/Safety = key 1, Pharmacist chat = key 2, Lab and embeddings = key 3 (a workflow that names a key you do not have uses an existing one) |
| `OPENFDA_API_KEY` | optional |
| `TELEGRAM_BOT_TOKEN` | only for the live bot (section 8b); the tests need none. If the token ever leaks: BotFather → `/revoke`, paste the new one here, run the setup again |
| `USER_HASH_SECRET` | any secret word (used to hash the Telegram id). Needed by `MAIN`; change it and every stored history is orphaned |

The check that the file is readable: `docker compose config --quiet` prints nothing when it is fine; an error
mentioning a line number means that line is not `NAME=value`.

## 4. Start the stack

```powershell
docker compose up -d
docker compose ps
```

You should see three services **running**: `n8n`, `postgres`, `qdrant`. The first start pulls the images
(a few minutes) and creates the database `mediexplain` with its 4 tables (`sql/init/`, runs **once**).

- n8n: `http://localhost:<N8N_PORT>` (default 5678)
- Qdrant dashboard: `http://localhost:<QDRANT_PORT>/dashboard` (default 6333)

Stop: `docker compose stop`. Start again: `docker compose start`. **Delete all data** (database, n8n, Qdrant):
`docker compose down -v` — only when you really want a clean start.

## 5. First visit to n8n, then load the workflows

1. Open n8n, create the owner account (any email/password; it stays on your computer). Skip the survey.
2. Load everything with one command:

```powershell
python scripts/dev/n8n_local_setup.py
```

It **deletes all workflows and credentials of your local n8n** (a dev database — never run it on a shared server),
then creates the credentials `Gemini - key 1…N` (from `.env`), `Qdrant - local`, `Postgres - mediexplain`, `Telegram - MediExplain`
and `Gemini TTS - key 1` (header auth for the voice), imports `SW_Reader`, `SW_Router`, `SW_Pharmacist`, `SW_Safety`,
`SW_Writer`, `SW_History`, `SW_Lab`, `SW_Voice`, `SW_Pipeline`, `MAIN - MediExplain`, `ERR - Error handler` and the baselines
`EVAL_Writer_v6`, `EVAL_Lab_v1`, and **publishes** them; it also imports `ING_Lab_guides` (manual) and `MAIN - Poller` (the live bot,
**not active**: you switch it on, section 8b), applies the database migrations in `sql/migrations/`, and adds the `TEST -` /
`EVAL -` workflows. You should see 32 workflows in the screen. The two secrets `MAIN` needs are written into the imported copies
only (the files in git hold placeholders). Everything takes several minutes.

To reload **one** workflow after changing it (about 15 seconds, keeps everything else):
`python scripts/dev/n8n_local_setup.py --only SW_Reader` (names without `.json`; several allowed).

Manual alternative (UI): Workflows → ⋯ → Import from file → pick the JSON; then open each Gemini/Qdrant node and
choose your credential. A sub-workflow must be **published** (top right) before another workflow can call it.

## 6. Load the knowledge bases into Qdrant

Qdrant data lives in a Docker volume, **not** in git. Two ways:

### A. Restore a snapshot — fastest, costs no quota (recommended)

Ask Person 1 for the files `drugs_sections.snapshot` (46 MB, complete: 1,508 points), `lab_guides.snapshot` (11 MB,
complete: 171 points) and `drugs_fixed.snapshot` (45 MB, complete: 1,377 points, saved 18 Oct) and put them in `backups/qdrant/` (create the folder). Then:

```powershell
python scripts/dev/qdrant_snapshot.py restore drugs_sections
python scripts/dev/qdrant_snapshot.py restore lab_guides
python scripts/dev/qdrant_snapshot.py restore drugs_fixed
```

Expected: `restored drugs_sections: 1508 points`, `restored lab_guides: 171 points`. (Person 1 makes a snapshot with
`python scripts/dev/qdrant_snapshot.py save <collection>`.)

### B. Build from scratch (needs internet and a Gemini key; hours on the free tier)

The raw FDA labels are already in git (`data/drugs_raw/`), so steps 1–2 are optional.

| Step | Command | Result |
| --- | --- | --- |
| 1. download labels (optional) | `python scripts/pharmacist/fetch_openfda.py` | `data/drugs_raw/*.json`, 59 drugs |
| 2. clean into 7 sections + alias table | `python scripts/pharmacist/build_dataset.py` | `data/drugs_processed/`, `data/brand_to_generic.csv` |
| 3. cut into chunks A and B | `python scripts/pharmacist/chunking.py` | `data/chunks/*.jsonl` — A 1,377, B 1,508 |
| 4. embed + load | `python scripts/pharmacist/load_qdrant.py` | collections `drugs_sections`, `drugs_fixed` |

The lab collection (171 MedlinePlus records, `data/corpus/lab_guides.jsonl`) is built the same way, resumable, with
key rotation: `python scripts/lab/load_lab_guides.py` (171 embeddings). The n8n workflow `ING_Lab_guides` does the same
from the screen (same point ids, so running both never duplicates); **each run re-embeds all 171 texts**, so run it
once a day at most.

Step 4 embeds 2,885 chunks. The free tier allows about **1,000 embeddings per key per day**, so with one key it
takes 3 days; with three keys one day. The script **resumes** where it stopped and switches keys by itself. When it
says "Daily quota used up", run it again later.

## 7. Run the automatic tests (no internet needed)

| Command | Expected |
| --- | --- |
| `python scripts/check_data.py` | `data check OK` |
| `node scripts/test_router.js` | `25/25 passed` |
| `node scripts/pharmacist/test_pharmacist.js` | 37 × `PASS`, then `all passed` |
| `node scripts/lab/test_lab_rules.js` | `pass 18`, `fail 0` |
| `node scripts/safety/test_safety_writer.js` | 61 × `PASS`, then `all passed` |
| `node scripts/lab/test_sw_lab.js` | 44 × `PASS`, then `all passed` (SW_Lab, SW_History, ING code) |
| `node scripts/main/test_main.js` | 85 × `PASS`, then `all passed` (MAIN, poller, SW_Pipeline, ERR, Reader/Voice fixes) |
| `python eval/main/score_pipeline.py` | `72/72 checks passed` (the saved end-to-end runs, see `eval/main/README.md`) |
| `node scripts/p6/test_eval_retrieval.js` | 8 × `PASS` (the retrieval evaluation's resolver and search builder) |
| `python eval/lab/check_history.py` | 18 × `PASS` (the saved History / Lab+History runs) |
| `python eval/lab/score_lab.py v1 v2` | the Lab prompt v1 vs v2 table |
| `python scripts/safety/run_eval.py score` | the Safety/Writer tables from the saved runs (v6 vs v7, final check 15/15) |
| `python eval/extraction/score_extraction.py eval/extraction/runs/v2 test_set/ground_truth` | `field exact-match 97.2%`, `INVENTED VALUES 0` |
| `python eval/pharmacist/score_pharmacist.py eval/pharmacist/runs/v1 eval/pharmacist/runs/v2 eval/pharmacist/runs/v3` | the v1/v2/v3 table |

Run `python scripts/check_data.py` **before every push**.

## 8. Run and test the workflows in n8n

Step by step, with what to click and what you must see: **[docs/09_Manual_Test_Guide.md](docs/09_Manual_Test_Guide.md)**.
In short: open `TEST - Router (5 cases)` → Execute workflow; open `TEST - Pharmacist RX-001` → Execute workflow
(about 1 minute, uses Gemini). Same from the command line:

```powershell
docker compose exec -e N8N_RUNNERS_BROKER_PORT=5699 n8n n8n execute --id=testRouter --rawOutput
```

Lab and History: `TEST - History (consent, 2 reports, /delete)` needs no model (10 requests against the database);
`TEST - Lab with history (consent, 3 reports, /delete)` runs the agent (about 8 minutes, 6 explained results). Both are
checked by `python eval/lab/run_lab_eval.py history_db` / `lab_history`, then `python eval/lab/check_history.py`.

Safety + Writer: open `TEST - Safety + Writer (LAB-001, RX-002)` → Execute workflow (4 Gemini calls) and read the
`Collect` node: the message, the voice script and the final-check verdict for each case. The full evaluation (a few
minutes and 10–16 Gemini calls each): `python scripts/safety/run_eval.py pipeline_v7` (also `pipeline_v6`,
`final_check`).

### 8b. The Telegram bot

The bot is the workflow `MAIN - Poller`: every 20 seconds it asks Telegram for new messages (Telegram answers at once when one
arrives) and hands each to `MAIN - MediExplain`. It needs **internet only** — no tunnel, no public address, no `WEBHOOK_URL`.

1. `TELEGRAM_BOT_TOKEN` and `USER_HASH_SECRET` in `.env`, then `python scripts/dev/n8n_local_setup.py`.
2. Check the token without printing it: `python -c "import re,urllib.request;t=re.search(r'TELEGRAM_BOT_TOKEN=(.*)',open('.env').read()).group(1).strip();print(urllib.request.urlopen(f'https://api.telegram.org/bot{t}/getMe').read()[:80])"` should print `{"ok":true,...`.
3. **Switch the bot on:** open `MAIN - Poller` in n8n → toggle **Active** (top right). Or from the terminal:
   `docker compose exec -e N8N_RUNNERS_BROKER_PORT=5699 n8n n8n publish:workflow --id=mainPoller`, then `docker compose restart n8n`.
   It stays on after restarts. **Switch it off** with the same toggle (or `n8n unpublish:workflow --id=mainPoller`, then restart).
4. In Telegram: open your bot, send `/start`; then a photo or a PDF of `test_set/documents/RX-001.png`.
   You should get "Got it. I am reading your document now ...", then the explanation (about 1.5–2.5 minutes for a prescription),
   then a voice note. Commands: `/start` `/help` (what it does), `/remember` (keep my lab values for trends), `/delete` (erase).
5. Look at what happened: n8n → Executions (`MAIN - MediExplain`, `SW_Pipeline`). Crashes: `error_log` table
   (`docker compose exec postgres psql -U <PG_USER> -d mediexplain -c "select * from error_log order by id desc limit 5"`).

Evaluations (each needs a daily quota, see the notes in docs/08): retrieval `python eval/retrieval/run_retrieval.py` then
`python eval/retrieval/score_retrieval.py`; the Reader on the test set `python eval/extraction/run_reader_n8n.py dev`
(also `test`, `bad`; change the Reader's key with `n8n_local_setup.py --only SW_Reader --reader-key 2`), then
`python eval/extraction/score_extraction.py eval/extraction/runs/v3_n8n test_set/ground_truth`. `n8n_local_setup.py --tests`
reloads only the `TEST -` / `EVAL -` workflows.

Without Telegram, the same logic runs from the `TEST - Pipeline: ...` workflows (files from `test_set/documents/`):
`python eval/main/run_pipeline.py commands` (no model) or `RX001`, `RX002`, `LAB001`, `LAB001pdf`, `bad` (each uses the models).

**Privacy to know:** the bot's own database stores nothing unless the patient sends `/remember` (then only lab values, never
the photo). But **n8n keeps the data of every execution** (the document, the values, the messages) for 14 days by default.
For anything beyond a demo set `EXECUTIONS_DATA_MAX_AGE` (hours) in `docker-compose.yml`, or switch execution saving off for
`MAIN` and `SW_Pipeline` (workflow settings).

## 9. Everyday commands

| I want to… | Command |
| --- | --- |
| rebuild `SW_Pharmacist.json` after changing its prompt or Code files | `python scripts/pharmacist/build_sw_pharmacist.py`, then `python scripts/dev/n8n_local_setup.py` |
| rebuild `SW_Lab.json` / `SW_History.json` / `ING_Lab_guides.json` after changing `prompts/LAB.md`, a Code file or the corpus | `python scripts/lab/build_sw_lab.py`, then `python scripts/dev/n8n_local_setup.py` |
| load the `lab_guides` collection | `python scripts/lab/load_lab_guides.py` |
| rebuild `SW_Safety.json` / `SW_Writer.json` after changing a prompt card or Code file | `python scripts/safety/build_sw_safety_writer.py`, `node scripts/safety/make_eval_cases.js`, then `python scripts/dev/n8n_local_setup.py` |
| rebuild `SW_Pipeline.json` / `MAIN_*.json` / `ERR_*.json` after changing a Code file | `python scripts/main/build_main.py`, `node scripts/main/test_main.js`, then `python scripts/dev/n8n_local_setup.py --only SW_Pipeline MAIN_MediExplain` |
| re-generate the 7 stub workflows | `python scripts/make_stubs.py` |
| rebuild the lab rules code from the CSV tables | `python scripts/lab/build_lab_code.py` |
| back up a collection | `python scripts/dev/qdrant_snapshot.py save <collection>` |
| export my workflow to git | n8n: open it → ⋯ → Download → save in `workflows/` (check there is no key inside) |
| see n8n logs | `docker compose logs -f n8n` |

## 10. Windows notes

- Use **PowerShell** for `git`. In Git Bash inside some editors `git` is not found.
- Git Bash rewrites `/home/...` paths. Prefix a command with `MSYS_NO_PATHCONV=1` or use PowerShell.
- Multi-line `git commit -m` with double quotes breaks in PowerShell 5: write the message in a file and use
  `git commit -F file.txt`.
- `python -I` (isolated mode) hides installed packages; our scripts need none, so it is fine either way.
- If your Python prints `UnicodeEncodeError`, the console is cp1252: set `PYTHONIOENCODING=utf-8`.
- Line endings are forced to LF by `.gitattributes`; the "CRLF will be replaced" git warnings are harmless.

## 11. Troubleshooting

| Problem | Cause | Fix |
| --- | --- | --- |
| `port is already allocated` | another program uses 5678 or 6333 | change `N8N_PORT` / `QDRANT_PORT` in `.env`, `docker compose up -d` |
| `failed to read .env: line N: key cannot contain a space` | a line of `.env` is not `NAME=value` | fix that line (never share the file) |
| n8n has no workflows | fresh database | `python scripts/dev/n8n_local_setup.py` |
| `service 'n8n' is not running` | stack stopped | `docker compose up -d` |
| a node says "too many requests" / HTTP 429 | Google free-tier limit | wait 1 minute; per-day limits come back after about 24 h; use another key's credential |
| a drug shows `found_in_db: false` with `error: "agent_failed"` | the label search failed (usually 429) — not "unknown drug" | same as above |
| "Workflow is not active and cannot be executed" | the called sub-workflow is not published | publish it (UI), or `n8n publish:workflow --id=<id>` then restart n8n |
| you changed a workflow but n8n runs the old one | n8n 2.x CLI publish keeps the old published version after a re-import | publish again in the UI, or re-run `n8n_local_setup.py` |
| `value too long for type character varying(36)` in the n8n log | a node `id` longer than 36 characters | use UUIDs as node ids (the builder scripts do) |
| a run hangs for many minutes | a Google call that never answers | workflows carry `executionTimeout` (10 min); stop with `docker compose restart n8n` |
| Qdrant collection missing / empty | not loaded yet | section 6 |
| `Access to the file is not allowed` (Read/Write Files node) | n8n may only read `/home/node/test_set` | already configured in `docker-compose.yml` |
| the bot does not answer | the poller is not **Active**, the token is wrong/revoked, or n8n is stopped | section 8b step 2 and 3; `getUpdates` answers 409 if somebody registered a webhook for this bot: `https://api.telegram.org/bot<token>/deleteWebhook` |
| the bot says "I could not read your document right now" for a clear photo | the Reader's key hit its limit (`gemini-3.8-flash`: 20 requests a day per key), or the model returned broken JSON twice | wait, or point the Reader at another key (credential in `SW_Reader`); a lab report uses 2 requests |
| 429 when loading the embeddings | free-tier embeddings 1,000/day/key (a batch of 40 texts counts as 40) | run the script again later, or add keys; do not re-run `ING_Lab_guides` repeatedly |
| `password authentication failed for user "mediexplain"` (n8n Postgres node), but n8n itself works | you edited `PG_PASSWORD` / `N8N_ENCRYPTION_KEY` in `.env` **after** the containers were created: they keep the old values. `n8n_local_setup.py` uses the running container's password, so it works; **do not** `docker compose up --force-recreate` / change docker-compose and recreate: n8n would start with the new password and be locked out of its own database | put the old values back in `.env`, or (only if you accept losing the local data) `docker compose down -v` and start again. *18 Oct: on the lead's machine `.env` was synchronised to the containers, and every variable of `n8n` and `postgres` now equals what compose would pass, so recreating them is safe there; a teammate who creates their containers from their own `.env` never has this problem* |
| the n8n CLI printed nothing readable for a workflow with embeddings | `--rawOutput` prints every vector (10 MB) | read the result in the screen, or check the Qdrant count |

## 12. n8n 2.x notes (why the image is pinned to 2.43.7)

Learned by running things for real; details in [docs/08_Project_Guide_and_Progress.md](docs/08_Project_Guide_and_Progress.md):
sub-workflows must be published; node ids ≤ 36 characters; the Agent option `batching` makes the agent loop (do not
use it); the old `toolHttpRequest` node fails — use the HTTP Request node as a tool; a Google call has no timeout of
its own — set `executionTimeout`; free-tier model limits are very different per model.

## 13. Not built yet

Nothing is missing from the build. Still to do: the retrieval and Reader measurements (they need the daily Gemini quota), the live
Telegram round trip by a person, the report and the slides — who does what: [docs/12_What_Each_Person_Does_Now.md](docs/12_What_Each_Person_Does_Now.md).
The seven stubs in `workflows/stubs/` are no longer used by `MAIN`; they remain for a fast demo without any model.
