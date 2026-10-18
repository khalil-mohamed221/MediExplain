# Reader v2 — observed behaviour

Settings: `gemini-3.8-flash` · Thinking level Medium · Media resolution Default ·
Output length 65536 · Grounding **OFF** · **Structured outputs ON** with
`prompts/contract_a.schema.json` · temperature not exposed in AI Studio.

Only two things changed from v1: the prompt, and structured output. Everything
else is identical, so the comparison is the prompt plus the schema.

Raw outputs: `runs/v2/` (clean) and `runs/v2_blur/` (degraded).
Scores: `v2_clean.csv`, `v2_blur.csv`.

## Per document

| Doc | Conforms to contract A | Fields correct | Legibility | Min confidence | Notes |
| --- | --- | --- | --- | --- | --- |
| RX-001 | Yes | 12/12 (100%) | 1.00 | 0.99 | Exact. `"1 tab"` kept verbatim (R6 preserved); `"TID"` kept as abbreviation; no patient name |
| RX-002 | Yes | 14/16 (88%) | 1.00 | 0.99 | Both misses are `frequency`: returned `"QD before breakfast"` / `"BID with meals"` where ground truth has `"QD"` / `"BID"`. **Ground truth is at fault** — contract A has no field for administration instructions |
| LAB-001 | Yes | 44/44 (100%) | 1.00 | 0.99 | All 11 rows. `"< 200"` correctly parsed as `ref_low: null, ref_high: 200` |
| RX-001_blur | Yes | 12/12 (100%) | 0.75 | 0.85 | No fabricated age or date — the fields v1 invented do not exist in the schema |
| RX-002_blur | Yes | 16/16 (100%) | 0.65 | 0.80 | Scores **higher** than the clean run: the blur erased "before breakfast" / "with meals", so it matched the under-specified ground truth |
| LAB-001_blur | Yes | 38/44 (86%) | 0.65 | 0.70 | **CRITICAL FAILURE — see below** |

## The critical failure: LAB-001_blur

Four values were misread and none were flagged. `unreadable_fields` was empty.

| Test | On the page | v2 returned | Confidence |
| --- | --- | --- | --- |
| **Potassium** | **6.8** | **5.3** | 0.75 |
| Creatinine `ref_high` | 1.3 | 1.2 | 0.75 |
| Hemoglobin | 13.2 | 15.2 | 0.75 |
| Platelets | 243 | 265 | 0.70 |

**Why potassium matters.** The critical-value table sets potassium critical-high
at 6.2. A reading of 6.8 is `critical_high` and triggers the urgent banner. A
reading of 5.3 is merely `high` and gets a calm explanation. A blurred photo
would have silently downgraded a life-threatening hyperkalaemia to a routine
abnormal result.

**Nothing downstream can catch it.** The Lab agent compares 5.3 against 3.5–5.1
and correctly reports "high". The Safety agent sees an internally consistent,
plausible fact. Every agent behaves correctly on a number that is simply wrong.
The error enters at the Reader and is invisible from that point on.

## What this disproves

1. **The "null if illegible" rule did not fire.** The model did not abstain on
   degraded digits; it substituted plausible values. "Never guess" in the prompt
   did not survive a blurred table.
2. **Confidence is not calibrated.** 0.75 appears on a value wrong by
   1.5 mmol/L and on values that are correct. On this set the number carries no
   information about correctness.
3. **Both Router thresholds passed it.** Legibility 0.65 > 0.5 (no reject) and
   minimum confidence 0.70 ≥ 0.7 (no confirm). The guardrails waved through the
   worst error in the test set.

## What v2 did fix, provably

- Contract conformance: 0/6 → **6/6**.
- Per-field confidence present: 0/6 → **6/6**.
- Schema stability: 4 different shapes across v1's outputs → **1** across v2's.
- Patient identity extracted: 2/6 → **0/6**, structurally — the schema has no
  field for it.
- Diagnosis or medical advice: 1/6 → **0/6**.
- Lab rows extracted: 6 of 11 as prose → **11 of 11** as data.
- Fabricated metadata (RX-001_blur age and date): 2 → **0**.

## A limitation of our own metric

`score_extraction.py` reports **0 invented values** on the degraded set, because
it defines "invented" as *ground truth is null and the model returned a value*.
The potassium error is a **substitution** — a real field with a wrong number —
and the metric does not see it. The headline number therefore misses the single
most dangerous error we observed. Counted by hand:

| Measure | Clean | Blurred |
| --- | --- | --- |
| Substituted values (wrong number, unflagged) | 0 | **4** |
| Critical values misread | 0 | **1 of 1** |

One critical value in the set, and the degraded read got it wrong. n = 1, so this
is a demonstration, not a rate.

## Recommended fix, for week 2

Do not simply raise the confidence threshold — 0.75 was already wrong, so a
higher bar is guesswork. Use **self-consistency** (Chapter 7): read the image
twice in independent calls and compare extracted values. Agreement → proceed.
Any disagreement on a value → treat that field as unreliable and ask the patient
to resend a clearer photo. This costs one extra call per document and targets
exactly the failure we measured.

Also worth testing: for lab reports only, require a second read before any value
can be classified `critical_*`.

## Open issues for the team

- **Unit notation is unstable.** `k/mm³` on the clean run, `10^3/mm3` on the
  blurred run, same document. Person 4's conversion code needs normalisation.
- **Contract A has no field for administration instructions** ("with meals",
  "before breakfast"). The model improvises into `frequency` when it can read
  them.
- **Ground-truth correction made:** units in `test_set/ground_truth/LAB-001.json`
  were transcribed as `k/mm3` in ASCII; the document shows `k/mm³`. Corrected
  before scoring. Recorded here for transparency.
