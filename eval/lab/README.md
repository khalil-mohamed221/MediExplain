# Lab evaluation

*Person 4's pieces (`SW_Lab`, `SW_History`, `ING — Lab guides`), built and measured by medo (P1) on 2026-10-18 in n8n 2.43.7
with Gemini `gemini-3.5-flash-lite`. Everything below can be re-scored without a model: `python eval/lab/score_lab.py v1 v2`.*

## 1. What is measured, and how

| What | Inputs | n8n workflow | Saved runs |
| --- | --- | --- | --- |
| Lab explanations, asma's prompt v1 (the "before") vs v2, through the same workflow | 6 reports, 18 abnormal results, `cases/lab_cases.json`: LAB-001 (real ground truth) + anemia, thyroid, SI units, three critical lows, all normal | `EVAL - Lab explanations v1 / (current prompt)` | `runs/v1/`, `runs/v2/` |
| `SW_History` against the real database: consent, 2 reports, a user without consent, `/delete`, bad requests | 10 requests | `TEST - History` | (printed by the run) |
| `SW_Lab` + `SW_History` together: consent → older report → today's report → `/delete` → report after the delete | LAB-001 + a 12 Aug report in mmol/L | `TEST - Lab with history` | `runs/history/` |
| `lab_guides` ingestion | 171 records | `ING_Lab_guides` | Qdrant count = 171 |

`python eval/lab/make_cases.py` writes the cases; `python eval/lab/run_lab_eval.py v1` / `current v2` runs them.

## 2. Prompt v1 → v2 (same workflow, same 6 reports, same scorer)

| Measure | v1 (asma) | v2 |
| --- | --- | --- |
| Statuses equal to the expected ones (decided by code) | 28/28 | 28/28 |
| Abnormal result left without explanation | 1/18 | 0/18 |
| Explanation on a normal result | 0 | 0 |
| **Explains the opposite direction too** (a high result explained with the causes of a low one) | **5/17** | **0/18** |
| Names cancers or organ failure | 4/17 | 0/18 |
| Tells the patient they have a condition ("you have too much iron", "is a sign of") | 5/17 | 0/18 |
| Clinical jargon (cirrhosis, hypothyroidism, hyperkalemia, bone marrow ...) | 6/17 | 0/18 |
| Advice (should / avoid / reduce your ...) | 0/17 | 0/18 |
| Contains a number | 0/17 | 0/18 |
| Over 40 words | 13/17 | 5/18 |
| Mean words per explanation | 62 | 32 |

How it went (the story for the prompt-engineering section):
- The **first v1 run** (not kept) already showed the problem with the code, not the prompt: `Glucose, fasting`, the exact
  wording on P2's real LAB-001 report, was **not recognised** by the rules, so that result got no test key, no explanation
  and no history. One alias in `data/lab_tests.csv` fixed it (`Glucose fasting`: names are compared with punctuation
  removed); `docs/11` lists it. v1 was then run again for the numbers above.
- Reading the v1 explanations showed what the first scorer did not measure: critical **high** potassium explained with the
  causes of **low** potassium ("diuretics, diarrhea, vomiting"); cancers listed under high platelets and high ALT;
  "you have too much iron". We **added the two metrics (opposite direction, cancers/organ failure) and re-scored v1**.
- v2 gives the direction in the input (`result: "very high"`), allows only that direction, two or three everyday causes,
  no numbers, no advice, no diagnosis, 45 words, and one example.
- Our own scorer was wrong once: it flagged "intense exercise" and "foods you eat" (causes) as advice and "dehydration" as
  jargon. We narrowed both patterns to real instructions and **re-scored both versions** (that is why v1 advice is 0).

Limits, said plainly:
- n = 6 reports / 17–18 abnormal results, **one run each** at temperature 0: a direction, not a rate. v1 run twice gave
  9/16 then 5/17 for "opposite direction" (the second after the alias fix).
- **v2 still names diabetes for HbA1c** ("can be linked to having prediabetes or diabetes"), which is the test's purpose and
  the "can be linked to" form the project allows (`docs/04`, Safety rule R2); but it breaks the card's own "do not name a
  disease" line. A model sentence with a spelled-out number ("over age eighty", TSH) passes the digit guard.
- For critical low platelets v2 gives only what the test is (the guide's causes there are the frightening ones we told it
  to skip). The urgent line, the value and the range come from code and are unaffected.
- The scorer is regexes: it cannot judge whether an explanation is medically right. Only the wording is measured.

## 3. SW_History (real database)

See the table of requests and answers in `docs/08` step 9. In short: no consent → nothing stored; `/delete` removes the
user, the documents and the lab results (verified in Postgres: 0 rows left); the previous value is stored in the test's
canonical unit and shown in the unit printed on today's report only when it can be converted; every SQL statement uses
parameters (a hash like `x'; DROP TABLE users;--` is rejected before reaching the database).
