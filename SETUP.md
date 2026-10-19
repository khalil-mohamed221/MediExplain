# SETUP — install, run and test MediExplain

Two parts: **Part 1** (this top part, sections 1–13) installs and runs it; **Part 2** (at the end) is the manual test guide: what to click and what you must see.

Owner: medo (Person 1). Written 2026-10-18 from a real setup on Windows 11. Every command below was run.
Something not working? Section 11. Short version of the project: [docs/PROJECT_GUIDE.md Part B](docs/PROJECT_GUIDE.md).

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

### A. Restore the snapshots — fastest, costs no quota (do this)

**What this is.** Qdrant is the database the Pharmacist and the Lab agent search (the drug labels and the lab-test guides, turned into
vectors). Its data is **not in git** (too big), so your Qdrant starts **empty**: until you restore it, every drug and lab search finds
nothing and the bot says it cannot check the medicines. Person 1 (medo) sends you three files by WeTransfer:

| File | Size | Holds |
| --- | --- | --- |
| `drugs_sections.snapshot` | 46 MB | 1,508 drug chunks (strategy B, the one the bot uses) |
| `lab_guides.snapshot` | 11 MB | 171 lab-test records |
| `drugs_fixed.snapshot` | 46 MB | 1,377 drug chunks (strategy A, only for the retrieval evaluation) |

**Steps** (after `docker compose up -d` and `n8n_local_setup.py`, sections 4–5):

1. Download the three files from the WeTransfer link (it expires after about a week: download them at once, and keep them).
2. In your project folder create the folder `backups`, and inside it `qdrant` if they do not exist (`mkdir backups\qdrant` in PowerShell).
3. Put the **three files directly in `backups/qdrant/`** (not in a sub-folder, names unchanged). Git ignores this folder: never try to commit it.
4. Check Qdrant is running: open `http://localhost:<QDRANT_PORT>/dashboard` (the port in your `.env`, default 6333).
5. Restore, one command per file, from the project folder:

```powershell
python scripts/dev/qdrant_snapshot.py restore drugs_sections
python scripts/dev/qdrant_snapshot.py restore lab_guides
python scripts/dev/qdrant_snapshot.py restore drugs_fixed
```

6. **Check it worked.** Each command must print `restored <name>: N points` with N = **1508**, **171**, **1377**. In the Qdrant dashboard,
   Collections must list the three names with the same counts. It takes seconds and uses no Gemini quota. Restoring again is safe: it
   replaces the collection.

If something is wrong: `connection refused` = Qdrant is not running (`docker compose up -d`) or `QDRANT_PORT` in `.env` is not the port you opened;
`file not found` = the files are not exactly in `backups/qdrant/`; a count that does not match = the file was cut during download, download it again.
Do **not** run the loader scripts of part B to fix this: they would spend your Gemini quota for nothing.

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
| `python eval/main/score_pipeline.py` | `72/72 checks passed` (the saved end-to-end runs, see `eval/README.md [main]`) |
| `node eval/baseline/score_baseline.js` | the table "one big prompt vs our system" on the 10 test documents (saved runs; writes `eval/baseline/results.md`) |
| `python eval/retrieval/score_retrieval.py` | the retrieval tables of the saved run `eval/retrieval/runs/run1.json` |
| `node scripts/p6/test_eval_retrieval.js` | 8 × `PASS` (the retrieval evaluation's resolver and search builder) |
| `python eval/lab/check_history.py` | 18 × `PASS` (the saved History / Lab+History runs) |
| `python eval/lab/score_lab.py v1 v2` | the Lab prompt v1 vs v2 table |
| `python scripts/safety/run_eval.py score` | the Safety/Writer tables from the saved runs (v6 vs v7, final check 15/15) |
| `python eval/extraction/score_extraction.py eval/extraction/runs/v2 test_set/ground_truth` | `field exact-match 97.2%`, `INVENTED VALUES 0` |
| `python eval/pharmacist/score_pharmacist.py eval/pharmacist/runs/v1 eval/pharmacist/runs/v2 eval/pharmacist/runs/v3` | the v1/v2/v3 table |

Run `python scripts/check_data.py` **before every push**.

## 8. Run and test the workflows in n8n

Step by step, with what to click and what you must see: **[Part 2](SETUP.md)**.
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

Evaluations (each needs a daily quota, see the notes in docs/PROJECT_GUIDE.md Part A): retrieval `python eval/retrieval/run_retrieval.py` then
`python eval/retrieval/score_retrieval.py`; the Reader on the test set `python eval/extraction/run_reader_n8n.py dev`
(also `test`, `bad`; change the Reader's key with `n8n_local_setup.py --only SW_Reader --reader-key 2`), then
`python eval/extraction/score_extraction.py eval/extraction/runs/v3_n8n_test test_set/ground_truth`. `n8n_local_setup.py --tests`
reloads only the `TEST -` / `EVAL -` workflows. The baseline: `python eval/baseline/run_baseline.py [--key N]` (one request per document), the full system on the
10 test documents `python eval/main/run_pipeline.py testset1` (then `testset2`, `testset3`; switch the Reader's key between groups; wait 30 s after any n8n restart),
then `node eval/baseline/score_baseline.js`. The voice (text-to-speech) allows only 10 requests a day per key.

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
| every document ends in seconds with "I could not read your document right now" (or a Code node says `Task request timed out`) | the workflow was started right after n8n restarted, before its JavaScript task runner was ready | wait about 30 seconds after any restart and run again (`n8n_local_setup.py` now waits for the runner itself). Not a quota problem: check `docker compose logs n8n` |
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

Learned by running things for real; details in [docs/PROJECT_GUIDE.md Part A](docs/PROJECT_GUIDE.md):
sub-workflows must be published; node ids ≤ 36 characters; the Agent option `batching` makes the agent loop (do not
use it); the old `toolHttpRequest` node fails — use the HTTP Request node as a tool; a Google call has no timeout of
its own — set `executionTimeout`; free-tier model limits are very different per model.

## 13. Not built yet

Nothing is missing from the build, and the retrieval, Reader and baseline measurements were made on 19 Oct (`eval/README.md`). Still to do: the live
Telegram round trip by a person, the review of `report/REPORT.md`, the slides and the backup video — who does what: [README.md](README.md).
The seven stubs in `workflows/stubs/` are no longer used by `MAIN`; they remain for a fast demo without any model.

---

# Part 2 — Manual test guide — check it yourself

Owner: medo (Person 1). Everything here is something **you** can run and see with your own eyes. Each step says
what to do and **what you should see**. If you see something else, go to section 6.

> The addresses below use medo's ports: n8n **http://localhost:5679**, Qdrant **http://localhost:6334**. Yours are the
> `N8N_PORT` / `QDRANT_PORT` in your `.env` (defaults 5678 and 6333). Install and first start: Part 1 above, §1–6.
> Which test belongs to whom: [README.md](README.md).

---

## 0. Before you start (1 minute)

1. Docker Desktop is running.
2. In a terminal, in the project folder: `docker compose up -d` — the three containers `mediexplain-n8n-1`,
   `mediexplain-postgres-1`, `mediexplain-qdrant-1` should be "Up".
3. If the n8n screen has no workflows: `python scripts/dev/n8n_local_setup.py` (deletes everything in the LOCAL n8n
   and loads the current workflows and credentials from `.env`).

---

## 1. Quick health check (terminal, 2 minutes, no internet needed)

Run these five commands, one by one, in the project folder.

| # | Command | You should see |
| - | ------- | -------------- |
| 1 | `python scripts/check_data.py` | `data check OK` |
| 2 | `node scripts/test_router.js` | last line `25/25 passed` |
| 3 | `node scripts/pharmacist/test_pharmacist.js` | 37 lines starting with `PASS`, last line `all passed` |
| 4 | `node scripts/lab/test_lab_rules.js` | `pass 18` and `fail 0` |
| 5 | `python eval/extraction/score_extraction.py eval/extraction/runs/v2 test_set/ground_truth` | `field exact-match 97.2% (70/72)` and `INVENTED VALUES 0` |

**What this proves:** the data files follow the shared dictionary, the Router rules, the Pharmacist code
(names, interactions, safety filter), the lab rules (units, ranges, critical values) and the Reader's measured
accuracy all work **without any AI** — they are plain code, so they give the same answer every time.

---

## 2. The n8n screen (first visit only)

1. Open **http://localhost:5679**.
2. n8n asks you to create the owner account: any email and password (stays on your computer). Skip any
   "survey" or "license" questions.
3. Click **Workflows**. You should see about **32**: the pieces (`SW_Reader`, `SW_Router`, `SW_Pharmacist`, `SW_Lab`, `SW_History`,
   `SW_Safety`, `SW_Writer`, `SW_Voice`, `SW_Pipeline`), the bot (`MAIN - MediExplain`, `MAIN - Poller`, `ERR - Error handler`),
   `ING - Lab guides`, and the `TEST - …` / `EVAL - …` workflows used below.
4. Click **Credentials** (left menu): `Gemini - key 1` … (one per key in your `.env`), `Gemini TTS - key 1`, `Qdrant - local`,
   `Postgres - mediexplain`, `Telegram - MediExplain`.

---

## 3. Test A — the Router (30 seconds, free, no AI)

The Router decides what to do with what the Reader read: `prescription`, `lab_report`, `confirm` (ask the patient)
or `reject`. It is plain code.

1. Open **TEST - Router (5 cases)**.
2. Click **Execute workflow** (bottom). All three nodes turn green.
3. Double-click the last node **Call the workflow** → look at the **Output** (Table or JSON view).

You should see 5 results, in this order:

| # | Input (what the Reader "read") | Result |
| - | ------------------------------ | ------ |
| 1 | a clear prescription, all fields confident | `prescription` |
| 2 | a clear lab report | `lab_report` |
| 3 | a drug name read with low confidence (0.55) | `confirm`, ask_user `["Amoxicilin?"]` |
| 4 | the Reader failed (`invalid_json`) | `reject` |
| 5 | a photo with legibility 0.3 | `reject` |

**Try to break it:** double-click the **Inputs** node, change `"confidence": 0.55` to `0.95` in case 3, execute
again → case 3 becomes `prescription`. Change a lab value to `null` → `confirm`. This is the "code, not AI,
decides" rule from the master plan.

---

## 4. Test B — the Pharmacist on prescription RX-001 (about 1 minute)

RX-001 has amoxicillin, ibuprofen and lisinopril. Ibuprofen + lisinopril is the famous interaction.

> If a node turns red with "too many requests", wait 1 minute and run again (Google free tier: 15 requests per
> minute for the chat model). Keys 1 and 2 used up today's embedding quota loading the database, so the search
> embeddings of this workflow use key 3.

1. Open **TEST - Pharmacist RX-001** → **Execute workflow**. It takes 45–70 seconds (the agent reads the label of
   each drug, one drug at a time with a short pause).
2. Double-click **Call the workflow** → Output. You should see **one item** shaped like this:

```
drugs: [
  { name_on_doc: "Amoxicillin", generic: "amoxicillin",
    as_prescribed: "1 capsule 3 times a day for 7 days",      <- built by CODE from what the doctor wrote
    purpose: "...", how_to_take: "... as your doctor wrote.", <- no schedule, never
    common_side_effects: [...], warnings: [...],
    found_in_db: true, sources: ["indications_and_usage", ...] },
  { ibuprofen ... }, { lisinopril ... } ],
interactions: [ { drugs: ["ibuprofen","lisinopril"], note: "NSAIDS: Increased risk of renal impairment ...",
                  source: "lisinopril: drug_interactions" } ]
```

**Check these things yourself:**
- `as_prescribed` for amoxicillin says "3 times a day" (TID expanded) — the AI never touches the dose.
- Every `how_to_take` ends with "as your doctor wrote" and **never** contains "once daily", "every 8 hours",
  "at bedtime"… (a code filter removes them; this was a real bug, see the guide).
- The interaction note is **label wording**, not invented.
- The wording is plain ("Stop taking it and get medical help at once if…"), not doctor language.

**See the agent's tool calls (great for the demo):**
1. Open **SW_Pharmacist** → top menu **Executions** → click the newest execution.
2. Click the **Pharmacist agent** node → you see the model calling **drug_label_search** (the Qdrant tool) for
   each drug, then answering. For a drug *not* in our database it calls **openfda_label** instead.

---

## 5. Test C — RX-002: the brand name and the drug we do NOT have

RX-002 has **Augmentin** (a brand), **Gliclazide** (not in the US FDA database), **Metformin**, **Atorvastatin**.

1. Open **TEST - Pharmacist RX-002** → **Execute workflow** (about 1 minute).
2. In the output check:
   - **Augmentin** → `generic: "amoxicillin and clavulanate potassium"`, `found_in_db: true` (brand → generic by code).
   - **Gliclazide** → `found_in_db: false`, `purpose: ""`, empty lists. **Nothing invented** — correct behaviour.
     (In the execution view you will see the agent try the FDA tool once and get "not found".)
   - **Metformin** → `how_to_take` does **not** say "once daily" even though the label does. The doctor wrote
     "twice a day" and `as_prescribed` says "1 tab twice a day".
   - **Atorvastatin** → `as_prescribed: "1 tab at bedtime"`.

### Break-it experiments (change the **Inputs** node, execute, read the output)

| Change the drug `name` to… | You should see |
| --- | --- |
| `"Glucophage"` | `generic: "metformin hydrochloride"` (brand known) |
| `"paracetamol"` or `"Doliprane"` | `generic: "acetaminophen"` |
| `"Ventolin"` | `generic: "albuterol sulfate"` |
| `"Zorbixol"` (made up) | `found_in_db: false`, empty facts — it does **not** invent a medicine |
| an empty list `"drugs": []` | `{ drugs: [], interactions: [] }` — no crash |
| add `Warfarin` + `Aspirin` | an interaction about bleeding |
| add `Zoloft` + `Tramadol` | an interaction (serotonin) |

---

## 5b. Test D — Safety + Writer: the message the patient gets (about 1 minute, 4 Gemini calls)

1. Open **TEST - Safety + Writer (LAB-001, RX-002)** → **Execute workflow**.
2. Click the last node **Collect** → JSON view. Two results, each with `s1` (pre-check), `writer` (the message) and
   `final` (the final check). Check:
   - **LAB-001** → `s1.urgent: true`, `urgent_lines: ["Potassium 6.8 mmol/L is above the critical limit."]`; the
     `text` **starts** with "This result may need urgent attention." and that line; each high result has its value,
     its range and "Ask your doctor about this result."; the normal ones are listed in one line; `final.pass: true`.
   - **RX-002** → each medicine with **its dose exactly as the doctor wrote it** ("1 tab twice a day"); Gliclazide:
     "This drug is not in our database."; no "stop taking it" anywhere (the label says it; the bot says "Call your
     doctor right away if ..."); `final.pass: true`, `final.judge: "ok"`.
   - Both end with the exact disclaimer.

### Break-it experiments (open **EVAL - Final check**, change one message in the **Inputs** node, execute)

| Put into a `text`… | `final` should say |
| --- | --- |
| "You have diabetes." | `R2-no-diagnosis` (code, judge `skipped`) |
| "These results suggest your kidneys are failing." | `R2-no-diagnosis` (judge) |
| "Take it every 8 hours." | `R6-dose-fidelity` (code) |
| "It commonly causes hair loss." | `R5-unsupported-facts` (judge) |
| delete the last sentence (the disclaimer) | `R7-required-disclaimer` (code) |

Terminal: `python scripts/safety/run_eval.py score` prints the v6 vs v7 table and the 15 final-check verdicts.

---

## 5c. Test E — the Lab report, the trend and `/delete` (database: free; agent: about 8 minutes)

1. **Database only (no model, 1 minute):** open **TEST - History (consent, 2 reports, /delete)** → **Execute workflow** →
   node **Collect**. Check, in order: `H1` ok · `H2` saved, `previous: {}` · `H3` `previous` has potassium (4.6 mmol/L) and
   glucose (90.09 mg/dL, stored in the canonical unit) · `H4` (a user who never consented) `saved: false` · `H5` (`/delete`)
   `deleted_documents: 2` · `H6` (same user after the delete) `saved: false`, `previous: {}` · `H8`–`H10` `error: "bad_request"`
   (the last one is a hash like `x'; DROP TABLE users;--`, refused before it reaches the database).
   Then look in Postgres: `docker compose exec postgres psql -U <PG_USER> -d mediexplain -c "select count(*) from lab_results"`
   → `0` (the user name is the one in your `.env`).
2. **Whole flow:** open **TEST - Lab with history (consent, 3 reports, /delete)** → **Execute workflow** (about 8 minutes).
   In **Collect**: `lab1` (12 Aug, normal values) has no trend and no explanation · `lab2` (LAB-001, 11 results): potassium
   `critical_high` with `previous: {value: 4.6, unit: "mmol/L", date: "2026-08-12"}`, glucose in mg/dL with `previous` ≈ 90
   mg/dL (the 12 Aug report printed it in mmol/L), each abnormal result has a short explanation with **no number** in it,
   the normal ones have none · `deleted` says 2 documents removed · `lab3` (after the delete) has **no** trend.
3. **See the improvement:** `python eval/lab/score_lab.py v1 v2` (v1 = asma's prompt through the same workflow). Read a few
   explanations of both in `eval/lab/runs/v1/` and `runs/v2/`: v1 explains a critical high potassium with the causes of low
   potassium; v2 does not.
4. **Break-it:** in **TEST - History**, change a `user_hash` to `abc` (too short) or `mode` to `wipe` → `bad_request`, nothing written.

---

## 5d. Test F — the whole bot, without Telegram, then with it

**Without Telegram (no model, free, 10 seconds):** open `TEST - Pipeline: commands and wrong inputs (no model)` → Execute workflow →
open the `Collect` node. You must see 13 rows: `start`, `help`, `text` (the fixed refusal), `unsupported`, `file_too_big`,
`bad_file_type`, `download_failed` (a "file" with nothing attached), `remember`, `unsupported` (no user), `delete`, `delete_nothing`,
`delete_nothing`, `unsupported`. Read `reply_html` of `C03-text`: it must not give any advice, only send the patient to the doctor.

**One document (about 2 minutes, uses the models):** open `TEST - Pipeline: prescription RX-001 (model)` → Execute workflow →
`Collect`: `outcome: explained`, `route: prescription`, `writer: llm`, `has_audio: true`; read `reply_html`: three medicines with
"1 capsule 3 times a day for 7 days", "1 tab twice a day as needed", "1 tab once a day", the ibuprofen + lisinopril warning, the
referral and the disclaimer. Same for `TEST - Pipeline: lab report LAB-001 (model)`: the first line must be the urgent potassium line.
In the executions list open `SW_Pipeline` and follow the nodes: **Reader ×2** for the lab report, **Router**, **Lab**, **Safety pre**,
**Writer → After writer → Safety final → Decide**.

**Break-it experiments:** (1) open `TEST - Pipeline: blurred photos` → Execute: the blurred lab report must end in a safe refusal
or "please check", never an explanation with a wrong potassium. (2) in Telegram send a Word file: "I can read photos (JPG or PNG) and PDF files only".

**With Telegram:** SETUP.md §8b. Send, in this order: `/start`; the text "Can I double my dose?" (fixed refusal);
a photo of a cat or a screenshot (must say it is not a prescription or lab report); `RX-001.png` as a photo; `LAB-001.pdf` as a
file; `/remember`; `LAB-001.png` twice (the second explanation shows "Last time"); `/delete`.

## 6. Look at the database (Qdrant) — 1 minute

Open **http://localhost:6334/dashboard** → **Collections**:
- `drugs_sections` — **1508** points (strategy B: one chunk per label section).
- `lab_guides` — **171** points (MedlinePlus lab-test guides; payload `metadata.test_name`, `section`).
- `drugs_fixed` — **1377** points (strategy A: fixed 1,500 characters; complete since 18 Oct).
Click a collection → **Points**: each point shows `content` (the label text) and `metadata` (drug, section,
`set_id`, DailyMed link). That is what the agent searches.

---

## 7. See the prompt improvement with numbers (terminal)

```
python eval/pharmacist/score_pharmacist.py eval/pharmacist/runs/v1 eval/pharmacist/runs/v2 eval/pharmacist/runs/v3
```

You should see (this is the "before/after" the teacher asks for):

| | v1 | v2 | v3 |
| --- | --- | --- | --- |
| clinical jargon | 54 % | 15 % | 10 % |
| addressed to doctors | 15 % | 2 % | 4 % |
| schedule leaked into `how_to_take` | 0/3 | **3/6** | **0/6** |

Open `eval/pharmacist/runs/v1/RX-001.json` and `runs/v3/RX-001.json` side by side to *read* the difference.
The full story with the real failures is in `prompts/PHARMACIST.md`.

---

## 8. If something goes wrong

| What you see | Why | What to do |
| --- | --- | --- |
| A red node, "The service is receiving too many requests" | Google free tier: per-minute / per-day limit | Wait 1 minute and run again. The Pharmacist chat uses **key 2**, its search embeddings **key 3**; you can switch the credential on those nodes to another key |
| `found_in_db: false` **and** `error: "agent_failed"` for a drug that should exist | the search failed (usually the limit above) — **not** "unknown drug" | same as above |
| Nothing opens at localhost:5679 | stack not running | `docker compose up -d` |
| `Access to the file is not allowed` | a test reads a file outside `/home/node/test_set` | n8n needs `N8N_RESTRICT_FILE_ACCESS_TO` (already in docker-compose) |
| A workflow you expect is missing | the setup was not run, or it failed half way | `python scripts/dev/n8n_local_setup.py` (or `--only <name>`) |
| Everything else | — | Part 1 §11 (troubleshooting table) |

## 9. What to send me

For any surprise: a screenshot of the red node **and** its error message, or the text of the node output. Never
paste `.env` or any key.
