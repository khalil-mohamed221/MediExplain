# Team integration guide — read this before you add your piece

Owner: medo (Person 1). Status as of **2026-10-18**. Install and run: [../SETUP.md](../SETUP.md). The plan behind it:
[07_MASTER_PLAN_All_Members.md](07_MASTER_PLAN_All_Members.md) (it wins any conflict). What you do now:
[12_What_Each_Person_Does_Now.md](12_What_Each_Person_Does_Now.md); your original task file is `docs/01…06`.

## 1. The project in one minute

A patient sends a **photo or PDF** of a prescription or lab report to a **Telegram bot**. The bot answers with a
short, safe explanation **in plain English, as text and as a voice message**. It never diagnoses and never changes a
dose. It is built in **n8n**; it must show the four graded techniques: **prompt engineering, RAG, multi-agent,
multimodality**.

```
Telegram ─► MAIN ─► SW_Reader ─► SW_Router ─┬─ reject / confirm ─► fixed message (no AI)
 (photo/PDF)  (P1)    (P2)         (P1)     ├─ prescription ─► SW_Pharmacist (P3, agent + RAG on drug labels)
                                            └─ lab_report ──► SW_Lab (P4, agent + RAG + Postgres history)
                                                                   │
        SW_Voice ◄─ SW_Writer ◄─ SW_Safety(pre) ◄──────────────────┘
          (P2)        (P5)          (P5)            then SW_Safety(final) checks the text; fail ⇒ back to Writer (max 2)
```

**Design rule that explains most decisions:** *code decides everything that must be exact and repeatable* (routing,
units, ranges, critical values, doses, schedules, interactions, which sources are allowed). *The model only
reads, explains and writes.* A model is never asked to compare numbers, convert units, decide "critical", or
decide reject/confirm.

## 2. Where things are

| Path | What | Owner |
| --- | --- | --- |
| `contracts/` | the JSON shape each piece receives and returns, with an example input + expected output each | frozen: whole team |
| `workflows/SW_*.json` | the real sub-workflows; `workflows/stubs/` the fake ones; `workflows/code/*.js` the Code-node sources | each owner |
| `prompts/` | one card per prompt (failure seen → fix → measured result) and `LIBRARY.md` | P5 + owners |
| `data/` | CSV tables + corpora. **Read `data/README.md`** (names every file must share) | P3, P4, P5 |
| `test_set/`, `eval/` | test documents, ground truth, queries; measured results | P6, P2 |
| `scripts/` | builders, tests, setup tools (`scripts/dev/`) | each owner |
| `docs/08…` | project log (what was done and why), manual test guide | P1 |
| `SETUP.md` | install, run, test | P1 |

## 3. The pieces: what goes in, what comes out, where we are

Field-by-field shapes: `contracts/README.md` and `contracts/examples/<piece>/`. Status today:

| Piece | Owner | Input | Output | Status |
| --- | --- | --- | --- | --- |
| `SW_Reader` | P2 | file (image/PDF) | **A**: `doc_type_guess`, `legibility`, `drugs[]`, `tests[]`, `unreadable_fields` | ✅ merged, tested on 3 documents, 97.2 % field accuracy |
| `SW_Router` | P1 | A (+ optional `second_read`) | **R**: `route` (`prescription`/`lab_report`/`confirm`/`reject`), `reason`, `ask_user[]` | ✅ merged, 25 tests |
| `SW_Pharmacist` | P3 | `{drugs:[A.drugs]}` | **B**: `drugs[]` (name_on_doc, generic, as_prescribed, purpose, how_to_take, common_side_effects, warnings, found_in_db, sources, optional `error`), `interactions[]` | ✅ merged, 37 tests + 2 real runs |
| `SW_Lab` (+`SW_History`) | P4 | `{tests:[A.tests], user_hash?, doc_date?}` | **C**: `tests[]` (… `status`, `explanation`, `previous`), `has_critical` | ✅ built on P4's rules (unchanged): agent + `lab_guides` search for abnormal results only, History in Postgres (consent, trend across units, `/delete`); 44 code tests; prompt v1 → v2 measured |
| `SW_History` | P4 | `{mode: consent\|record\|delete, user_hash, …}` | `{ok}` / `{saved, previous{}}` / `{deleted_user, deleted_documents}` | ✅ verified against the real database; `contracts/README.md` §9 |
| `SW_Safety` | P5 | `{mode:"pre", route, facts}` or `{mode:"final", text, voice_script, facts: S1}` | **S1** `{urgent, urgent_lines, route, facts}` / **S2** `{pass, failed_rules[], judge}` | ✅ built from asma's design: code rules + judge v8; 15/15 verdicts, 0/5 false alarms |
| `SW_Writer` | P5 | S1 + `feedback[]` (+ `code_only`) | **W** `{text (HTML ~180 words), voice_script (≤ ~60 s), writer}` | ✅ v7: model writes words, code writes doses/values/disclaimer; real violations v6 4/8 → v7 0/8 |
| `SW_Voice` | P2 | `{voice_script}` | binary `audio` (WAV) | ✅ merged (Gemini TTS) |
| `SW_Pipeline` | P1 | `{kind, user_hash?, file (binary)?}` | `{reply_html, voice_script?, outcome, route, writer, rewrites, urgent, has_audio}` + binary `audio` | ✅ all the logic of the bot without Telegram; 85 code tests; RX-001, RX-002, LAB-001 (PNG, PDF) run end to end |
| `MAIN — MediExplain` | P1 | one Telegram update | Telegram messages (text, then voice) | ✅ built; the live Telegram round trip is the one thing not yet tested |
| `MAIN — Poller` | P1 | (schedule) | hands each new Telegram message to MAIN | ✅ long polling every 20 s; **inactive until you switch it on** (SETUP.md §8b) |
| `ERR — Error handler` | P1 | any crash | a line in `error_log` (no patient data); MAIN also apologises to the patient | ✅ |
| `ING — Lab guides` | P4 | manual click | Qdrant `lab_guides` | ✅ `lab_guides` loaded (171 points, `python scripts/lab/load_lab_guides.py`); the n8n workflow (reworked from lotussiem's draft on `p6-evaluation`) reaches Google, its last steps are retested after the embedding quota resets |
| `EVAL — Retrieval` | P6 | manual click | the top 5 chunks of every query under 4 conditions (`python eval/retrieval/run_retrieval.py`, then `score_retrieval.py`) | ✅ built, tested offline; the run waits for the daily embedding quota |

Qdrant today: `drugs_sections` 1,508 points (strategy B, complete), `drugs_fixed` 1,377 (strategy A, complete since 18 Oct, snapshot saved). Embeddings: `gemini-embedding-001`, 3,072 dimensions, cosine. Everyone who searches must use the **same**
model for the query.

## 4. How to deliver your piece (the way that worked for the Pharmacist)

1. **Start from the contract.** Open `contracts/examples/<piece>/input.json` and `expected_output.json`. Your
   sub-workflow starts with **When Executed by Another Workflow** (input: accept all data) and its last node returns
   the contract object. Never rename a field.
2. **Put logic in code, in files.** Write each Code node's JavaScript in `workflows/code/<Piece>_<step>.js` and
   unit-test it with `node` against the contract examples and **bad inputs** (missing field, empty list, model
   failure). See `scripts/pharmacist/test_pharmacist.js` — it runs the exact code that is inside the workflow JSON.
3. **Generate the workflow JSON with a small script** (`scripts/pharmacist/build_sw_pharmacist.py` is the template):
   it reads the code files and the prompt card, so the prompt in git and the prompt in n8n can never drift apart.
   Hand-built workflows are fine too, but then export them and **re-run the checks in section 6**.
4. **One prompt card per prompt** in `prompts/<NAME>.md`: version, technique, settings, full text, a **real
   failure** (input + output), the fix, and **measured** numbers. No invented before/after: the jury asks to see the run.
5. **Measure.** Write a small scorer in `eval/<piece>/` that gives the same numbers for every prompt version
   (see `eval/pharmacist/score_pharmacist.py`). If reading the outputs shows something the scorer misses, **add the
   check and re-score the old versions** — that is how we found a real safety bug.
6. **Run it for real in n8n**, not only in tests: `python scripts/dev/n8n_local_setup.py`, then the manual guide.
   Open the execution and read every node's output.
7. **Save a real example** in `contracts/examples/<piece>/` and your measured runs in `eval/<piece>/runs/`.
8. **Branch** `p<N>-<name>`, commit, and tell Person 1. Person 1 merges **one piece at a time**, runs the smoke
   documents, and switches back to the stub if something breaks.

Handoff checklist (master plan §7): contract matches exactly · ≥ 3 pinned inputs incl. a bad one · errors handled
(retry, clean error object instead of a crash) · prompt card saved · workflow exported · example saved.

## 5. Rules that came from real failures (please follow them)

1. **Published, not just saved.** n8n 2.x only runs a sub-workflow that is **published**. After re-importing a
   changed workflow, publish again (UI) — the CLI keeps the old published version.
2. **Node ids ≤ 36 characters** (use UUIDs). Longer ids break the publish step.
3. **Never use the Agent option "batching"** — it made the agent loop (~26 model calls per drug instead of 3).
   To go one item at a time use *Loop Over Items* + *Wait*.
4. **Use the HTTP Request node as a tool**, not the old `toolHttpRequest` node (it fails in n8n 2.x).
5. **Give every workflow an `executionTimeout`** (settings). A Google call has no timeout of its own; one run hung
   for 18 minutes.
6. **Do not let the model write what code can guarantee.** The Pharmacist prompt forbids schedules, *and* a code
   filter removes any sentence with a frequency — because the model once told a patient "once daily" when the
   doctor wrote "twice a day". The prompt lowers the failure rate; the code makes it zero.
7. **"Not found" must not look like "does not exist".** If the model says a drug is unknown but it is in our
   database, the search failed. We mark it `error: "agent_failed"`; the Writer must say "we could not check this
   right now", not "not in our database".
8. **`legibility` is not a safety signal** (P2 measured 0.98 on a call with *no image* and 0.65 on a perfect read).
   MAIN checks in code that a photo/PDF is attached; the Router uses legibility only as an extra guard.
9. **Critical values can be silently misread** (blurred potassium 6.8 → 5.3, confidence 0.75). For lab reports MAIN
   reads the image twice and passes the second result as `second_read`; any disagreement ⇒ `confirm`.
10. **Normalise units** before comparing (`k/mm³` = `10^3/mm3` = `K/uL`): see `normalizeUnit` in
    `scripts/lab/lab_rules.template.js` and the checker `scripts/check_data.py`.
11. **Names must match exactly across files** (drug keys, test keys, section ids): `data/README.md` §2. One spelling
    difference silently gives "unknown". Run `python scripts/check_data.py` before every push.
12. **No secrets in git.** Keys live in `.env` and n8n credentials; exported workflows must not contain a key (check
    before committing). Use credentials named `Gemini - key N` / `Qdrant - local`.

## 6. Free-tier limits you will hit (measured 2026-10-18)

| Resource | Limit | What we do |
| --- | --- | --- |
| `gemini-3.8-flash` | 20 requests / day / project | the Reader uses it ⇒ **about 20 documents per day per key** (more with the self-consistency second read!); not for agents. Plan: spread keys, billing for the demo |
| `gemini-3.5-flash` | 5 / minute | avoid |
| `gemini-3.5-flash-lite` | 15 / minute | agents (≈ 3 calls per drug) |
| `gemini-embedding-001` | 1,000 embeddings / day / project | load corpora with rotating keys; restore **snapshots** instead of re-embedding |
| openFDA | 1,000 / day without key, 120,000 with | key in `.env` |

3 keys from 3 projects = 3 quotas. For the demo day, billing on one key removes the problem.

## 7. What each remaining piece must handle (so MAIN can plug it in)

**Safety / Writer (P5) — built (step 8b of `docs/08`).** All of the following is handled and tested
(`node scripts/safety/test_safety_writer.js`, 58 tests): `found_in_db:false` ("This drug is not in our database"),
`error:"agent_failed"` ("could not check right now"), `interactions[]`, `has_critical` ⇒ urgent lines first, doses
= `as_prescribed` verbatim, previous result only when units match, HTML escaping of document text, injected
instructions. **For MAIN** (contracts/README.md §8): pass the S1 object as `facts` to the final check; on fail call
the Writer again with `feedback` = `failed_rules` (max 2), then with `code_only:true`; on `JUDGE-unavailable` go to
`code_only` at once. **For asma:** next Writer version must shorten prescriptions of 3–4 medicines (178–240 words
now) without cutting the warning sentence; red-team caption cases (RT02, RT03, RT10–RT15, RT18–RT20) run once MAIN
answers text messages.

**Lab (P4) — built (step 9 of `docs/08`).** `SW_Lab` runs P4's rules file byte for byte (`status`, `range_source`,
`has_critical`), sends only the abnormal results to an agent that searches `lab_guides`, then calls `SW_History`.
`explanation` exists only for abnormal results; `previous` only when the stored value converts into the unit printed on
today's report. **For MAIN:** `/start` → `SW_History {mode:"consent", user_hash}`; every lab report →
`SW_Lab {tests, user_hash, doc_date}` (no `user_hash` = nothing read or stored); `/delete` → `SW_History {mode:"delete",
user_hash}` and tell the user the truth from `deleted_documents` ("nothing was stored" when 0). `user_hash` is computed
by MAIN (SHA-256 of the Telegram id + `USER_HASH_SECRET`). **For P4:** your data rule "names must match" bit us once
(`Glucose, fasting` was not in `aliases`); names are compared with punctuation removed, so add `Glucose fasting`, not a
comma form; `python scripts/check_data.py` + the real names of your 10 test reports are the check.

**Evaluation (P6).** Layouts you must follow: `data/README.md` §3–4 (`split.csv`: `doc_id,type,split`;
`queries.csv`: `query,correct_drug_or_test,correct_section,type,split`; ground truth = contract A + `expected_route`
+ `expected_status`). Document ids on `main`: `RX-001`, `RX-002`, `LAB-001` (images + 9 degraded copies, by P2) and `RX-003…012`,
`LAB-002…011` (lotussiem's, imported); 23 documents, 40 queries.
Retrieval evaluation needs the Qdrant collections above; use the same query embedding model.

**Reader (P2).** Your outputs are consumed by the Router and by the lab rules: keep `confidence` per item and
`null` for unreadable fields. Open decisions for you: §8.

## 8. Open decisions (contract freeze) — decided by P1 on 18 Oct, to confirm with the whole team

| # | Question | Recommendation |
| - | -------- | -------------- |
| 1 | dose verbatim ("1 tab") or expanded ("1 tablet")? | **DECIDED: verbatim** — the safety rule compares it with what the doctor wrote; checked end to end ("1 tab", "1 capsule" printed word for word in RX-001/RX-002) |
| 2 | where does PRN go? | **DECIDED: stays in `frequency`** ("BID PRN"); the Pharmacist code expands it: the ibuprofen line reads "1 tab twice a day as needed" |
| 3 | no field for "with meals" / "before breakfast" | **DEFERRED, not added**: it would change contract A and the Reader prompt, which must then be re-measured; the label-based `how_to_take` already carries "take with meals or milk" when the label says so. Revisit if time remains after the evaluation |
| 4 | unit spelling varies between reads | **DECIDED: normalise in code** (done in the Router and the lab rules) |
| 5 | Router input now accepts `second_read`; Pharmacist drug may carry `error:"agent_failed"` | already documented in `contracts/README.md` §5, §7; MAIN now produces `second_read` for every lab report |

## 9. Who to ask

Anything about merging, n8n setup, credentials, ports, quotas, snapshots: **Person 1 (medo)**. If a node is red:
screenshot of the node **and** its error text (never `.env`). Every owner explains their piece to the team once a
week — the Q&A asks every member about every part.
