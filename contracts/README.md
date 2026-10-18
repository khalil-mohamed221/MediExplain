# Contracts (frozen after week 1)

Owner: medo (Person 1) keeps this file; each example folder belongs to the piece's owner (see [OWNERS.md](../OWNERS.md)).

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
   unchanged. Why: `eval/extraction/v2_observations.md` (blurred photo misread critical potassium
   with confidence 0.75). See `prompts/ROUTER.md`.
6. **n8n 2.x only calls published sub-workflows.** Every `SW_*` workflow must be published
   (active) before MAIN can call it. CLI: `n8n publish:workflow --id=<id>`, then restart n8n.
   **After re-importing an updated workflow, publish it again in the UI.** In n8n 2.43.7 the CLI
   publish does not move the published version of a re-imported workflow, so MAIN silently keeps
   calling the old one (seen on SW_Pharmacist, 18 Oct: runs used the first draft).
7. **Contract B drug may carry `"error": "agent_failed"`** (with `found_in_db: false`) when the Pharmacist
   agent could not run (quota, timeout). The Writer must then say "we could not check this medicine right
   now", not "not in our database". Absent in normal runs.

## Handoff checklist (copy from master plan section 7)

Before asking Person 1 to merge your real sub-workflow:
- [ ] Input and output match the contract exactly (names, types, allowed values).
- [ ] Tested with at least 3 pinned inputs, including one bad input (missing field, empty list).
- [ ] Errors handled: retry on API calls, clean error output instead of a crash.
- [ ] Prompt version saved in `prompts/` with its card.
- [ ] Workflow exported to Git.
- [ ] Example input + expected output saved in `contracts/examples/<your piece>/`.
