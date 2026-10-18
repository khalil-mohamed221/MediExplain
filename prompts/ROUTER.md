# ROUTER — prompt library

Owner: medo (Person 1). Agent: **Router**. Sub-workflow: `SW_Router`.
Receives **contract A** (Reader output), returns **contract R**. Tests: `node scripts/test_router.js`.

---

## ROUTER-v1

- **Agent / role:** Router — decides `prescription`, `lab_report`, `confirm` or `reject`.
- **Technique:** guardrail in code, no prompt. The master plan forbids letting the LLM decide
  reject/confirm. The prescription/lab classification already comes from an LLM: the Reader's vision
  call (`doc_type_guess`), which sees the image. A second, text-only LLM call on the extracted JSON
  would see less than the Reader did and adds one call per run, so v1 has none. The Router only
  cross-checks that guess against the extracted items.
- **Settings:** none (Code node). Thresholds: legibility < 0.5 → reject; item confidence < 0.7 → confirm.
- **Legibility is NOT a safety signal** (Person 2, 18 Oct): 0.65 on a degraded photo read perfectly
  (RX-002), 0.98 on a call with **no image at all** (the Reader invented a urinalysis). The < 0.5 reject
  stays only as a cheap extra guard (a false reject just asks for a resend). What the Router cannot
  catch: a fabricated document. MAIN therefore checks **in code** that a photo or PDF is attached
  before calling the Reader.
- **Rules, in order:**
  1. Reader returned `error`, `doc_type_guess = other`, legibility < 0.5, or no drug and no test → `reject`.
  2. The guess does not match the content (e.g. "prescription" with only lab rows) → `confirm`.
  3. Any item of the chosen route with confidence < 0.7, a lab row with no number, or an entry in
     `unreadable_fields` → `confirm`, and `ask_user` lists those items (`"Amoxicilin?"`).
  4. Optional `second_read` (a second, independent Reader output of the same file): any value or
     unit the two reads disagree on → `confirm`. Units are compared in a canonical form, so
     `k/mm³` and `10^3/mm3` count as the same.
  5. Otherwise → `prescription` or `lab_report`.
- **Failure seen (from Person 2's runs, `eval/extraction/v2_observations.md`):** `LAB-001_blur` —
  the blurred photo turns critical potassium **6.8 into 5.3** with confidence **0.75**. Rules 1–3 let it
  through as `lab_report` (`node scripts/test_router.js`, row "real run v2_blur/LAB-001_blur.json").
- **Fix:** rule 4 (self-consistency, Person 2's recommendation). MAIN must call `SW_Reader` twice and
  pass the second output as `second_read`.
- **Result:** the blurred read paired with the clean read → `confirm`, asking about Potassium,
  Hemoglobin and Platelets values (the 3 values the two reads disagree on). Unit notation alone no longer
  triggers confirm. n = 1 document; this shows the rule works, not a rate. Not yet measured: whether two
  independent reads of the *same* blurred photo disagree. Measure that on the bad-photo set before
  claiming the failure is fixed.
