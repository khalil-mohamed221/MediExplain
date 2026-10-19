# Retrieval evaluation: run1.json  (40 queries, 142 searches, saved 2026-10-19 12:36)
Collections at run time: {'drugs_sections': 1508, 'drugs_fixed': 1377, 'lab_guides': 171}

## Drug queries (31): chunking A vs B, with and without the drug filter

| condition | Hit@1 | Hit@4 | MRR | Precision@4 | Drug hit@4 | n |
| --- | --- | --- | --- | --- | --- | --- |
| A raw | 0.79 | 1.00 | 0.89 | 0.60 | 1.00 | 28 |
| A filtered | 0.86 | 1.00 | 0.93 | 0.67 | 1.00 | 28 |
| B raw | 0.82 | 0.96 | 0.89 | 0.61 | 1.00 | 28 |
| B filtered | 0.86 | 1.00 | 0.92 | 0.68 | 1.00 | 28 |

## Lab queries (9)

| condition | Hit@1 | Hit@4 | MRR | Precision@4 | Drug hit@4 | n |
| --- | --- | --- | --- | --- | --- | --- |
| lab raw | 0.78 | 0.89 | 0.83 | 0.22 | 1.00 | 9 |
| lab filtered | 0.78 | 1.00 | 0.87 | 0.25 | 1.00 | 9 |

## Drug queries, dev half only

| condition | Hit@1 | Hit@4 | MRR | Precision@4 | Drug hit@4 | n |
| --- | --- | --- | --- | --- | --- | --- |
| A raw | 0.81 | 1.00 | 0.91 | 0.62 | 1.00 | 16 |
| A filtered | 0.81 | 1.00 | 0.91 | 0.66 | 1.00 | 16 |
| B raw | 0.81 | 1.00 | 0.89 | 0.58 | 1.00 | 16 |
| B filtered | 0.81 | 1.00 | 0.89 | 0.59 | 1.00 | 16 |

## Drug queries, test half only

| condition | Hit@1 | Hit@4 | MRR | Precision@4 | Drug hit@4 | n |
| --- | --- | --- | --- | --- | --- | --- |
| A raw | 0.75 | 1.00 | 0.86 | 0.56 | 1.00 | 12 |
| A filtered | 0.92 | 1.00 | 0.96 | 0.69 | 1.00 | 12 |
| B raw | 0.83 | 0.92 | 0.88 | 0.65 | 1.00 | 12 |
| B filtered | 0.92 | 1.00 | 0.96 | 0.79 | 1.00 | 12 |

## By query type (Hit@4 / MRR)

| type | A raw | A filtered | B raw | B filtered |
| --- | --- | --- | --- | --- |
| brand_name | 1.00 / 1.00 (n=5) | 1.00 / 1.00 (n=5) | 1.00 / 1.00 (n=5) | 1.00 / 1.00 (n=5) |
| direct | 1.00 / 1.00 (n=7) | 1.00 / 1.00 (n=7) | 1.00 / 1.00 (n=7) | 1.00 / 1.00 (n=7) |
| interaction | 1.00 / 0.67 (n=5) | 1.00 / 0.90 (n=5) | 0.80 / 0.61 (n=5) | 1.00 / 0.80 (n=5) |
| patient_wording | 1.00 / 0.94 (n=8) | 1.00 / 0.94 (n=8) | 1.00 / 0.91 (n=8) | 1.00 / 0.91 (n=8) |
| vague | 1.00 / 0.67 (n=3) | 1.00 / 0.67 (n=3) | 1.00 / 0.83 (n=3) | 1.00 / 0.83 (n=3) |

## Out-of-corpus queries: top-1 similarity score of the raw search, against queries that have an answer

- B raw: with an answer min 0.685 / mean 0.773; out of corpus max 0.752 / mean 0.667

## Queries where the system (B filtered / lab filtered) has no correct chunk in the top 4

