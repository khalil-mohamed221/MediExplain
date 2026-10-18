# What we changed in the team's work — and why

Owner: medo (Person 1). 2026-10-18. Every line below was checked against git (the files compared are the
branch tips on GitHub and `main`), and the history of every original is kept: nothing was force-pushed or deleted
from history; each branch was merged with `git merge --no-ff`.

**Short answer**

| Teammate / branch | Changed? | Size |
| --- | --- | --- |
| Person 2 — `p2-reader` (yassine) | **Yes, 3 small fixes** + 2 findings turned into rules; **then, building MAIN: 4 fixes in `SW_Reader` and `SW_Voice`** (§1b) | 4 files, 15 lines added / 7 removed; then `SW_Reader.json`, `SW_Voice.json`, `prompts/READER.md` |
| Person 3 — `ons-feature` (ons) | **Yes, replaced by a rebuild** (the idea kept, the content not) | 51 files: 21 rewritten in place, 30 removed |
| Person 4 — `p4-lab-rag` (mohamedaziz) | Merged exactly as delivered, then **one alias added** (a real failure) and `SW_Lab` / `SW_History` / `ING` built on their rules, which run **unchanged** | 1 line of `data/lab_tests.csv` (+ the 2 files generated from it) |
| lotussiem — `p6-evaluation` | Their draft `SW_Lab` and `ING_Lab_guides` **reworked** (kept byte-identical in `workflows/drafts/p6/`); their 20 test documents **imported selectively** (converted, rendered as images); their 40 queries **replaced** by 40 checked retrieval queries; the branch itself is **not merged** | §3b, §3c |
| Person 5 — `p5-prompts-safety` (asma) | **Merged as delivered**, 3 conflicts resolved for main, their 2 prototype workflows moved to `workflows/drafts/p5/`; then `SW_Safety`/`SW_Writer` built from their design, **new versions appended** to their cards (Writer v7, judge v8) | every prompt version of theirs kept; placeholders replaced ("Pending" in `eval/safety/README.md`, the "-"/"no" index rows of `LIBRARY.md`); 5 contract examples replaced by real outputs |

---

## 1. Person 2 — Reader and Voice (`p2-reader`, merged)

Their work (SW_Reader, SW_Voice, 3 documents + 9 degraded copies, ground truth, scorer, 6 scored runs, report
section 5) was merged first and **kept intact**. We changed:

| # | File | What was wrong | Evidence | What we did |
| - | ---- | -------------- | -------- | ----------- |
| 1 | `scripts/parse_reader_output.js` and the Code node inside `workflows/SW_Reader.json` | Gemini copies a table cell that wraps over two lines ("Glucose,⏎fasting") as a **real line break inside a JSON string**; `JSON.parse` rejects it, so the Reader would answer `invalid_json` on the clean lab report | their own committed `eval/extraction/runs/v2/LAB-001.json` could not be parsed | **How:** line breaks and tabs become spaces before parsing (inside JSON they are only whitespace, so the data is unchanged). The Code node in the workflow was updated to the same code. **Check:** all 3 clean runs now parse (`tests=11`, `drugs=3`, `drugs=4`) |
| 2 | `eval/extraction/score_extraction.py` | (a) read files with the Windows default encoding and crashed; (b) the degraded runs (`RX-001_blur.json`) were looked up as ground truth `RX-001_blur.json`, which does not exist, so they were skipped — the "degraded" score could not be reproduced; (c) same crash on the raw model output | running it printed a traceback, then "no ground truth for …_blur.json" | **How:** read UTF-8, parse with `strict=False`, map `*_blur/_angle/_shadow` to the clean document's ground truth (exactly what `test_set/documents/README.md` says). **Check:** it reproduces their numbers: clean **97.2 % (70/72)**, 0 invented values; degraded rows match `v2_blur.csv` |
| 3 | `docker-compose.yml` | their two lines (`./test_set` volume, `N8N_RESTRICT_FILE_ACCESS_TO`) are **kept**; we only added `N8N_PORT` / `QDRANT_PORT` variables and pinned the n8n image to 2.43.7 | — | needed because 5678/6333 were already taken on one machine |

**Their findings, turned into rules (nothing of theirs was overruled):**

| Their finding | What we did |
| ------------- | ----------- |
| Critical potassium 6.8 read as 5.3 on a blurred photo, confidence 0.75, nothing flags it | Router accepts a `second_read` (second independent Reader run); **any disagreement ⇒ `confirm`**. Tested: blurred read vs clean read ⇒ `confirm` on potassium, hemoglobin, platelets. MAIN calls the Reader twice for every lab report (`SW_Pipeline`); if the second read fails the bot refuses (fail closed). |
| The Reader invents a document when given no image (legibility 0.98) | recorded in `prompts/ROUTER.md`; MAIN checks in code that a file is attached (`SW_Pipeline` "Request" node, tested); legibility is not used as a safety signal |
| Unit spelling varies (`k/mm³` vs `10^3/mm3`) | the Router compares units in a canonical form; P4's lab rules already normalise them |
| 4 contract questions (dose verbatim, PRN, instructions field, units) | listed with a recommendation in `docs/10_Team_Integration_Guide.md` §8 — **need the team's decision** |

**Not changed, but you should know:** the Reader uses `gemini-3.8-flash`, which allows **20 requests per day** on the
free tier (measured). That is about 20 documents a day per key (a lab report uses 2 requests, 3 if a read is repeated).

### 1b. Reader and Voice, found by running them inside the bot (18 Oct evening)

| # | File | What was wrong | Evidence | What we did |
| - | ---- | -------------- | -------- | ----------- |
| 4 | `workflows/SW_Reader.json` | the workflow **read a fixed file from disk** (`/home/node/test_set/documents/RX-001.png`) whatever MAIN sent: a test harness left in. With a missing file it would have explained a sample prescription as the patient's | read in the workflow | the Reader uses the binary MAIN attaches (property `data`). The disk file is read only when the input has an explicit `test_file` (how the extraction was run); with neither, the Reader answers `error: no_file` and the Router rejects. Credential: `Gemini - key 4` (the old one was P2's own account) |
| 5 | `SW_Reader.json` (prompt + Code node) and `prompts/READER.md` (**v3**) | the prompt says "matching the schema" but the Google node cannot enforce one and the prompt never lists the keys; the model chose its own (`result` for `value`, `flag` for `printed_flag`, numbers as text) and its thinking tokens used up the 4,096-token output cap. Through the bot the first lab report was "please check all 11 values" | 5 direct calls with the old prompt (`eval/main/runs/reader_prompt/old_*.txt`): value usable 2/5, printed flag under the right key 0/5 | prompt v3 (keys named + a lab example, v2's text otherwise kept), `maxOutputTokens` 16,384, and the Code node accepts a number written as text and the usual alternative key names. New prompt: 4/4 and 4/4. **Their 97.2 % extraction measurement is not repeated yet** (daily limit); the v2 rules and glossary are untouched |
| 6 | `workflows/SW_Voice.json` | the `Edit Fields` node set `voice_script` to **one fixed sentence** ("This result may need urgent attention. Your potassium is high ..."): every patient would have heard the potassium sentence | read in the workflow | `={{ $json.voice_script }}`; the credential is a header-auth credential `Gemini TTS - key 1` created by the setup script (the old one was P2's own account); 3 tries |
| 7 | `scripts/dev/n8n_local_setup.py` | neither workflow was imported by the setup (it also deleted them) | the full import listed 20 workflows without them | both added with fixed ids `swReader`, `swVoice` |

---

## 2. Person 3 — drug RAG and Pharmacist (`ons-feature`, replaced)

This is the big one, so the reasoning is written out. Their branch had the right **idea** (download FDA labels →
two chunkings → Qdrant → an agent) and we kept that structure and the file names where we could. The content was
not usable:

| What we found (measured) | Consequence |
| ------------------------ | ----------- |
| The label fetched for **metformin was "sitagliptin and metformin"**, for lisinopril "lisinopril and hydrochlorothiazide", for amoxicillin "amoxicillin and clavulanate" — a plain-name search returns combination products first (the task file warns about it) | the bot would explain the wrong medicine |
| Every vector was `[0.1] * 384` (a placeholder) | no real similarity search, so chunking A vs B could not be compared |
| 10 drugs, 5 sections; side effects were empty for OTC drugs | far from the planned ~60 drugs and the data dictionary's 7 sections |
| Output not contract B: `sources` was `["openFDA","Qdrant"]`; `as_prescribed` had a dangling "for" when no duration; no brand lookup; interactions from 4 hand-typed entries (2 pairs, each written both ways); a Python script, not an n8n sub-workflow | MAIN could not call it |

**What we did, and how** (all in `scripts/pharmacist/`, `workflows/code/SW_Pharmacist_*.js`,
`prompts/PHARMACIST.md`):

1. **Exact generic-name query** (`openfda.generic_name.exact`), newest label, **oral first**, **adult products** —
   the first rebuild still returned an IV label for acetaminophen/pantoprazole and a children's syrup. 59 drugs.
2. **The 7 section ids of the data dictionary**, headings and cross-references stripped; **188 aliases**
   (openFDA brands + short names + common Tunisian/French brands); ambiguous aliases dropped.
3. **Chunks:** A = 1,377, B = 1,508. **Real embeddings** (`gemini-embedding-001`, 3,072-d), loader that resumes,
   rotates keys and survives a network drop.
4. **`SW_Pharmacist` as a real n8n workflow:** brand→generic and `as_prescribed` in code → agent with two tools
   (`drug_label_search` filtered to the drug, `openfda_label` fallback) → code assembles contract B → interaction check
   in code from the label text. 37 tests on the exact code in the workflow.
5. **Prompt v1 → v3 with numbers** and the failures found (card in `prompts/PHARMACIST.md`): jargon 54 % → 10 %; a
   dosing schedule copied from the label (contradicting the doctor) 0/3 → 3/6 → 0/6 thanks to a code filter.

**Where their work is:** the merge commit `d24843c` and the branch `origin/ons-feature` keep every original file.
Of their 51 files: 0 kept as they were, 21 rewritten in place (same names: `fetch_openfda.py`, `build_dataset.py`,
`chunking.py`, `load_qdrant.py`, `drug_list.csv`, 16 per-drug JSON files), 30 removed or renamed (the 10 + 10 per-drug
chunk files; the interaction dictionary; 4 per-drug files whose names changed because the drug key now carries the
salt, e.g. `metformin` → `metformin_hydrochloride`; the Python agent `pharmacist_agent.py` and 4 small helper scripts).

*Our own slip, fixed:* one commit on `main` (`7bfed42`) removed their files by mistake while committing something
else; the next commit (`065b3a7`) restored them, and only then was the rebuild merged. No history was rewritten.

**For ons — what to take from it:** (1) always check the first result's `generic_name` matches what you asked;
(2) a placeholder vector hides every retrieval problem; (3) `SW_Pharmacist` and the interaction check are now yours to
explain in the Q&A — `docs/08_Project_Guide_and_Progress.md` §2 has the reasoning, `docs/09` the hands-on test.

---

## 3. Person 4 — lab knowledge base and rules (`p4-lab-rag`, merged as delivered)

**Nothing of theirs was changed**: the 46 tests, ranges, 11 critical values, 47 conversions, the 171-record
corpus, the lab rules and their 18 tests are byte-identical to the branch (verified by comparing file hashes). Their
tests pass on `main`.

What we added, in files **we** own: their note asked for `data/unit_conversions.csv` to be in the data dictionary
and the checker. Done: `data/README.md` documents it and `scripts/check_data.py` now verifies that every rule's test
exists, `to_unit` is the test's canonical unit, and `multiply_by`/`add` are numbers (all 47 rows pass).

Their other note — that `p5-prompts-safety` also writes `data/critical_values.csv` in a format that fails the checker —
is handled by keeping their version when P5 is merged.

**What we built on top (18 Oct) and the one change to their data:**

| File | Change | Why |
| ---- | ------ | --- |
| `data/lab_tests.csv` (+ regenerated `scripts/lab/lab_rules.js`, `workflows/code/SW_Lab_rules.js`) | alias `Glucose fasting` added to `glucose` | P2's real LAB-001 report prints **"Glucose, fasting"**; the rules did not recognise it, so that result got no test key: no explanation, no history. Names are compared with punctuation removed, so this one alias also matches "Glucose, fasting" / "Glucose (fasting)". A first attempt with a comma inside the cell broke the CSV columns (`check_data` failed, one of their tests failed) and was reverted. `check_data` OK, their 18 tests pass. The other names that do not match in lotussiem's 10 reports (Neutrophils, Lymphocytes, Ketones, pH, total T3/T4, "Glucose, Random") are tests outside our list: left as they are |
| `sql/init/01_mediexplain.sql` | `lab_results` gets `value_std`, `unit_std` + two indexes; idempotent `sql/migrations/002_lab_results_std.sql` for existing databases | their own rules say SW_History must store `value_std` so a trend works across units, but the table had no column for it |
| `prompts/LAB.md` | v1 (asma's) untouched; **v2 appended** with the failure, the fix and the measured result | iterative improvement (`eval/lab/README.md`) |
| `workflows/code/SW_Lab_rules.js` | **used unchanged** as the "Lab rules" node (a test checks it byte for byte) | — |

**P4's design choices (from their week-1 notes, kept here when `docs/04_Person4_notes.md` was removed — be ready to defend them):**

- *Code decides the status, never the LLM.* LLMs make arithmetic and unit mistakes; a medical comparison must be exact and repeatable.
- *The printed range always wins.* The default range is used only when the report prints none; the output then says `range_source: "default"`.
- *Critical limits are compared in the canonical unit.* Glucose 2.5 mmol/L = 45 mg/dL, below the 50 mg/dL limit, so it is critical.
- *Strict vs inclusive limits follow the source.* Chemistry uses "less than / greater than" (potassium 6.2 is high, 6.3 is critical); hematology uses "≤ / ≥" (Hb 6.0 is critical). `critical_values.csv` has no column for this, so the code keeps the list `INCLUSIVE_CRITICAL`.
- *One chunk per question section, no extra splitting.* Sections are 200–3,200 characters (median 1,224), at most about 800 tokens. The page's questions ("What do the results mean?") match what patients ask.
- *"What is …?" is merged into `used_for`* (the data dictionary allows four lab sections only; the definition is what the explanation needs most).
- *Shared pages are stored once per test* (RBC indices for MCV/MCH/MCHC, cholesterol for total/LDL/HDL, PT/INR), so the filter `metadata.test_name = <test key>` always finds the page.
- *Default ranges with no upper limit are left out* (`check_data.py` needs both bounds; "below 150" is stored as 0–150). HDL has no default row but is still checked when the report prints its range.
- *Contract C is unchanged.* `SW_Lab_rules.js` adds internal fields (`value_std`, `unit_std`, `guide_url`, `notes`); `toContractC()` strips them, and a test checks the result equals `contracts/examples/lab/expected_output.json`.
- *When the patient's sex is unknown, the widest adult range is used, with a note* (contract A has no sex field; an optional `sex` field would let the code use the right range for hemoglobin, creatinine, ferritin).

## 3b. lotussiem — Lab workflows from `p6-evaluation` (reworked, not merged)

Their `SW_Lab` (16 nodes) and `ING_Lab_guides` (6 nodes) had the right idea: rules, Qdrant search, an explanation, then
history in Postgres. What stopped us using them as they were (found by reading them; the originals are kept in
`workflows/drafts/p6/`):

| In their draft | In the rebuilt version |
| --- | --- |
| manual trigger; MAIN cannot call it | "When Executed by Another Workflow" |
| `key=YOUR_GEMINI_LLM_KEY` in two URLs, no credentials | n8n credentials `Gemini - key 3`, `Qdrant - local`, `Postgres - mediexplain` |
| `host.docker.internal` for Qdrant and the corpus | `http://qdrant:6333`; the corpus is carried in a generated Code node (the repository is private) |
| one node id of 18 characters | UUIDs |
| an older copy of the rules code (22 KB vs the 36 KB merged one) | P4's merged file, unchanged |
| the assembly step read `evaluated[0]` for every row, so a multi-test report would copy the first test onto all rows (read, not run) | one item per test through the whole flow; tested on LAB-001 (11 tests) |
| an explanation for **every** test through a raw HTTP call to `gemini-3.8-flash` (20 requests/day) | an agent with the `lab_guides` search tool, **abnormal results only**, `gemini-3.5-flash-lite`, one at a time |
| previous value returned without checking the unit | stored as `value_std`; shown only if it converts into today's unit |
| SQL built by pasting `user_hash` and the test name into the text | every query uses parameters; the hash is validated first |
| no `/delete`, no consent | `consent` / `delete` modes; no consent = nothing stored |
| `ING` re-run duplicates points (random ids) | deterministic ids (same as the Python loader) |

## 3c. lotussiem — test documents and queries from `p6-evaluation` (imported, converted)

`python scripts/p6/import_testset.py` reads their files straight from `origin/p6-evaluation` with `git show` (their branch is not
merged: it was cut from an older `main` and would overwrite `README.md` and `docker-compose.yml`). What it does and why:

| Their file | What we did | Why |
| --- | --- | --- |
| 20 documents `rx_001..010.md`, `lab_001..010.md` | kept as they wrote them in `test_set/documents/p6_source/` (byte-order mark removed); each also **rendered as a PNG** `test_set/documents/RX-003..RX-012.png`, `LAB-002..LAB-011.png` | the Reader reads a picture, not Markdown. Ids shifted because `RX-001`, `RX-002`, `LAB-001` are P2's: `rx_N → RX-(N+2)`, `lab_N → LAB-(N+1)`. The title inside the picture still shows their old id |
| their ground truth (`"dosage": "10mg"`, values as text, `"flag": "LOW"`) | converted to contract A + `expected_route` + `expected_status` (`test_set/ground_truth/<ID>.json`): `strength` "10 mg", `dose` null (these documents print no number of tablets), numbers as numbers, `LOW/HIGH/CRITICAL` → `L/H`, ranges split into `ref_low/ref_high`; `expected_status` per test key from the printed flag (critical direction from the value) | `data/README.md` §4. Their interactions are kept as `expected_interactions`. Tests whose name is not in `data/lab_tests.csv` (T3, T4, neutrophils, lymphocytes, ketones, pH, random glucose) get no expected status: tests outside our list, left as they are |
| `split.csv` (`document_id,set`, 10 dev / 10 test) | `doc_id,type,split`, same dev/test assignment | `data/README.md` §3 |
| `queries.csv` (40 queries) | **replaced** by `scripts/p6/make_queries.py`: 40 retrieval queries, each with one correct (drug or test, section) and a word that must be in that text, checked against the corpus before writing | most of theirs ask about the document ("What is the doctor's name?", "What is the patient's age?") or have no answer in a drug label ("Is there a refill?"): a retrieval metric on them would measure nothing. Their layout lacked the `split` column and used ids such as `lisinopril_ibuprofen` that are not keys |
| 5 smoke documents | **not imported** yet | they carry "Expected output" notes inside the document body; to be cut and rendered when the smoke tests are run |
| `README.md`, `contracts/README.md`, `docker-compose.yml`, `data/*.csv` copies | **not imported** | older versions of files that `main` already holds in newer form (the data files are P4's and identical or older) |

---

## 4. Person 5 — prompts and safety (`p5-prompts-safety`, merged 2026-10-18)

**Kept exactly as delivered:** `prompts/WRITER.md` (v1–v6), `prompts/SAFETY_JUDGE.md` (v1–v7),
`prompts/SAFETY_DESIGN.md`, `prompts/LAB.md` (v1 draft), `test_set/redteam.csv` (20 cases, 5 unseen),
`eval/safety/*`. Merge commit `8fb570c`, authorship in the message.

| # | File | What was the problem | What we did |
| - | ---- | -------------------- | ----------- |
| 1 | `prompts/PHARMACIST.md`, `READER.md`, `ROUTER.md` | add/add conflict: their files were v1 placeholders ("Result: Pending") for pieces already built and measured on `main` | kept `main`'s cards (theirs stay in the branch history) |
| 2 | `data/critical_values.csv` | the format conflict noted by P4 | their branch had already taken P4's version in its own merge with `p4-lab-rag`: nothing to do, P4's file is unchanged |
| 3 | `workflows/stubs/SW_Safety.json`, `SW_Writer.json` | they built their prototypes **inside the stub files**. They start from a manual trigger with hard-coded test text, so MAIN could not call them, and the test chain would lose its stubs | `main`'s generated stubs kept; their two workflows and `SW_Safety_checks.js` moved **byte-identical** to `workflows/drafts/p5/`. They are the source of the real `SW_Safety` / `SW_Writer` (next section) |

**What we found when reviewing (their work is the starting point, these are the gaps):**
- The full Writer prompt text is only in their draft workflow; `WRITER.md` lists the changes between versions.
- The PASS/FAIL tables in `eval/safety/` have no saved inputs or outputs, so they cannot be re-run. We re-measure with
  saved runs (`eval/safety/runs/`).
- Their design decision is good and is kept: **R4 and R7 in code, the judge for R2, R3, R5, R8.** Following the design
  rule we also move **R1** (urgent line first) and **R6** (dose exactly as prescribed) into code, and add the
  regex starters for R2/R3 from `docs/05` as a code layer before the judge.
- Their draft R4 check passes any text containing the word "doctor" (so "no need to see a doctor" passes); the
  judge received the code's result and had to copy it back, and it never received the facts, so R5 could not work
  (their own v6 note says so). The pre-check (critical values → urgent lines) was not built.

**What we built from it (branch `p5-safety-writer`, 18 Oct)** — `SW_Safety` and `SW_Writer` as real n8n workflows,
generated by `scripts/safety/build_sw_safety_writer.py`, 58 tests, measured in n8n. The reasoning is in `docs/08`
step 8b. What changed in **their** files (append-only, nothing of theirs deleted):

| File | Change |
| ---- | ------ |
| `prompts/WRITER.md` | v1–v6 untouched; **v7 added** (marked "added by medo"), with its full prompt and real numbers; a note saying where their full v6 text is |
| `prompts/SAFETY_JUDGE.md` | v1–v7 untouched; **v8 added** (same) |
| `prompts/LIBRARY.md` | index rows filled from the cards (they all said "-" / "no") |
| `eval/safety/README.md` | their header kept; "Pending integration testing" replaced by the measured results |
| `contracts/examples/safety/input_final.json`, `expected_output_final*.json`, `writer/input.json`, `writer/expected_output.json` | replaced by real outputs (lab example, v7); `facts` in the final-check input is now the S1 object, S2 carries `judge` (contracts/README.md §8) |

Their v6 Writer prompt is run **verbatim** as the "before" (`workflows/eval/EVAL_Writer_v6.json`, copied from their draft
by the build script), on the same inputs and model as v7: messages with a real safety violation v6 4/8 → v7 0/8. Their
design (code for R4/R7, judge for R2/R3/R5/R8) is what the final check does.

## 5. Not merged yet (untouched)

- **The `p6-evaluation` branch itself** is never merged (see §3b, §3c: its useful parts were imported and reworked; the
  rest is older than `main`). It stays on GitHub as it is.

---

## 6. New things that are ours (for completeness)

`SW_Router` (+ 25 tests, prompt card), `SW_Safety` + `SW_Writer` code, builder, tests and evaluation
(`workflows/code/SW_Safety_*.js`, `SW_Writer_*.js`, `SW_shared_safety_text.js`, `scripts/safety/`,
`eval/safety/cases/`, `eval/safety/runs/`), `scripts/dev/n8n_local_setup.py`, `scripts/dev/qdrant_snapshot.py`,
`SETUP.md`, `docs/08–11`, key rotation in the loader, port variables in `docker-compose.yml`,
`contracts/README.md` §5–7 (Router `second_read`, n8n 2.x publishing, `agent_failed`).
