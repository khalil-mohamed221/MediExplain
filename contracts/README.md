# Contracts (frozen after week 1)

Owner: medo (Person 1) keeps this file; each example folder belongs to the piece's owner (see [README.md](../README.md)).

The JSON shapes that pass between sub-workflows. **Changing one needs the whole team.**
Field names, types and allowed values are defined by the examples in `examples/<piece>/`,
which are also the single source of truth for the stubs (`python scripts/make_stubs.py`).

| Piece | Owner | Input example | Output example(s) | Contract |
| --- | --- | --- | --- | --- |
| `SW_Reader` | P2 | `reader/input.json` | `reader/expected_output.json`, `..._lab.json` | A |
| `SW_Router` | P1 | `router/input.json` (= A) | `router/expected_output.json`, `..._confirm.json` | R |
| `SW_Pharmacist` | P3 | `pharmacist/input.json` | `pharmacist/expected_output.json` | B |
| `SW_Lab` (+ `SW_History`) | P4 | `lab/input.json` | `lab/expected_output.json` | C |
| `SW_Safety` pre-check | P5 | `safety/input_pre.json` | `safety/expected_output_pre.json` | S1 |
| `SW_Writer` | P5 | `writer/input.json` (= S1 + `feedback`) | `writer/expected_output.json` | W |
| `SW_Safety` final check | P5 | `safety/input_final.json` | `safety/expected_output_final.json`, `..._fail.json` | S2 |
| `SW_Voice` | P2 | `voice/input.json` | binary `audio` (MP3/WAV) | - |

## Decisions added when the stubs were built (confirm in the week-1 meeting)

1. **`SW_Safety` is one workflow with two modes.** MAIN sends `"mode": "pre"` or `"mode": "final"`
   in the input. (The master plan has one `SW_Safety` box used twice but no field to tell the calls apart.)
2. **S1 contains `route`** (master plan section 5 version). Person 5's file omits it; the master plan wins.
3. **`SW_Reader` stub** returns the lab example when the input has `"stub_variant": "lab"`.
4. **`SW_Voice` returns binary only**, in the property named `audio`.
5. **`SW_Router` input = contract A + optional `second_read`** (a second, independent `SW_Reader`
   output of the same file). Any value the two reads disagree on gives `confirm`. Contract R is
   unchanged. Why: `eval/README.md [extraction v2]` (blurred photo misread critical potassium
   with confidence 0.75). See `prompts/LIBRARY.md [ROUTER]`.
6. **n8n 2.x only calls published sub-workflows.** Every `SW_*` workflow must be published
   (active) before MAIN can call it. CLI: `n8n publish:workflow --id=<id>`, then restart n8n.
   **After re-importing an updated workflow, publish it again in the UI.** In n8n 2.43.7 the CLI
   publish does not move the published version of a re-imported workflow, so MAIN silently keeps
   calling the old one (seen on SW_Pharmacist, 18 Oct: runs used the first draft).
7. **Contract B drug may carry `"error": "agent_failed"`** (with `found_in_db: false`) when the Pharmacist
   agent could not run (quota, timeout). The Writer must then say "we could not check this medicine right
   now", not "not in our database". Absent in normal runs.

8. **Safety / Writer, added when the real `SW_Safety` and `SW_Writer` were built (18 Oct; all additive, no field
   renamed).** Examples in `examples/safety/` and `examples/writer/` are now real outputs (lab example, v7).
   - Final check input: `facts` = **the S1 object** returned by the pre-check (a bare contract B/C is accepted
     too). The check needs `urgent_lines` (R1) and each `as_prescribed` (R6).
   - S1 may carry `"error": "bad_input"` (route not prescription/lab_report, or no `drugs`/`tests`).
   - S2 always carries `"judge": "ok" | "skipped" | "unavailable"` (+ `judge_reasoning` when it ran). `skipped` = a
     code rule already failed, the model was not called. `unavailable` comes with rule `JUDGE-unavailable` and
     `pass: false`: not verified = not sent.
   - Writer input may carry `"code_only": true`: the message is built from the facts alone, no model (safe by
     construction: it passes every code rule, tested on all eval cases). W also carries `writer` (`llm` /
     `code_only`), `dropped_sentences`, and `"error": "bad_input"` with empty text on a bad S1.
   - **MAIN loop:** final fails → Writer again with `feedback` = S2's `failed_rules`, at most 2 times → then Writer
     with `code_only: true` and send that. If the only failed rule is `JUDGE-unavailable`, go to `code_only` at once
     (a rewrite cannot help).

9. **`SW_History` (new, 18 Oct; not in the master plan's contract list) and the Lab.** `contracts/examples/history/`.
   Contract C is unchanged; `SW_Lab` input = `{tests: [contract A tests], user_hash?, doc_date?, sex?}`.
   - `SW_History` takes `{mode, user_hash, ...}` with **mode** `consent` (MAIN's `/start`: stores that the user agrees),
     `record` (SW_Lab calls it with every result + `value_std`; it returns the previous values and stores the new
     ones) or `delete` (`/delete`: removes the user, their documents and their lab results, and says how many).
   - **No consent, nothing stored:** `record` for a user who never sent `consent` answers `saved: false` and writes
     nothing. `SW_Lab` stores only when it receives `user_hash`; without one it neither reads nor writes history.
   - `user_hash` = SHA-256 of the Telegram id + `USER_HASH_SECRET`, computed by MAIN (6-128 characters `A-Za-z0-9_-`;
     anything else is refused with `{"error": "bad_request", ...}`). The raw Telegram id never reaches the database.
   - The previous value is stored in the test's canonical unit (`value_std`, `unit_std`) and `SW_Lab` returns it in contract
     C `previous` converted into the unit printed on the new document; if it cannot be converted `previous` is `null`
     (never two values in different units). A `SW_History` failure only means no trend; today's result is still returned.
   - Database: `lab_results` gained `value_std`, `unit_std` (`sql/migrations/002_lab_results_std.sql`, applied by
     `scripts/dev/n8n_local_setup.py`; also in `sql/init/`).
   - n8n credential `Postgres - mediexplain` (id `postgresMediexplain`); sub-workflow ids `swLab`, `swHistory`.

10. **MAIN / `SW_Pipeline` (new, 18 Oct; MAIN is not in the master plan's contract list).** Contracts A, R, B, C, S1, S2, W and
    the History messages are unchanged. `SW_Pipeline` input: `{kind, user_hash?, mime_type?}` + the file as binary property `data`;
    `kind` is one of `file`, `start`, `help`, `remember`, `delete`, `text`, `unsupported`, `file_too_big`, `bad_file_type`. Output:
    `{reply_html, outcome, ...}`; for a document also `voice_script, route, writer, rewrites, urgent, has_audio` and the binary `audio`.
    - `SW_Reader` takes the attached binary `data` (an optional `test_file` path reads a file from `test_set/` for tests). No file
      at all gives `{error: "no_file"}`.
    - `MAIN` calls the Reader once, once more on a failure, and a **second time for every lab report** (`second_read`); if the second
      read cannot be had the Router is given an error and rejects (fail closed).
    - `user_hash` is passed to `SW_Lab` for every lab report; History stores only for a user who sent `/remember`.
    - The text typed by the patient and the photo caption are never passed to a model.

## Handoff checklist (copy from master plan section 7)

Before asking Person 1 to merge your real sub-workflow:
- [ ] Input and output match the contract exactly (names, types, allowed values).
- [ ] Tested with at least 3 pinned inputs, including one bad input (missing field, empty list).
- [ ] Errors handled: retry on API calls, clean error output instead of a crash.
- [ ] Prompt version saved in `prompts/` with its card.
- [ ] Workflow exported to Git.
- [ ] Example input + expected output saved in `contracts/examples/<your piece>/`.
