# Reader v1 — observed failures

Settings: gemini-3.8-flash, Thinking Medium, Grounding OFF, Structured outputs OFF.
Raw outputs: runs/v1_raw/

| Doc | Valid JSON? | Invented values | Wrong frequency | Wrong unit/range | Added commentary | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| RX-001 | Yes | 0 | Expanded to prose ("Three times a day (TID)") | n/a | No | Key "prescriptions"; no confidence; wrong field names; missing keys instead of null |
| RX-002 | Yes | 0 | Lumped into one string | n/a | No | Key "medications" - different from RX-001; dose/freq/duration not separated; EXTRACTED PATIENT NAME + DATE |
| | LAB-001 | No - prose only | 0 | n/a | No - all units/ranges correct | Yes, heavily | Diagnosed diabetes + kidney dysfunction; gave emergency advice; false refusal ("cannot prescribe"); returned only 6 of 11 rows (dropped all normal values) |
| RX-001_blur | Yes | 2 (age 58 vs 54; date 15/08/2024 vs 11/10/2026) | Kept verbatim this time | n/a | No | FABRICATED patient age and date with no uncertainty flag; drugs all correct; schema changed again vs clean RX-001 (dose/instructions/notes); extracted PII |
| RX-002_blur | Yes | 0 | Kept verbatim | n/a | No | Bare ARRAY, no top-level key (3rd distinct shape); key "dosage" holds strength here but dose in RX-001 clean - same name, different meaning; all 4 drugs correct; no PII this run |
| LAB-001_blur | JSON present but wrapped in prose | 0 | n/a | n/a | Yes, 2-line preamble | Correctly identified it as a lab report and refused; extracted 0 of 11 values; 4th top-level shape {"prescription": []}; OPPOSITE behaviour to clean LAB-001 (which diagnosed) - same doc, same prompt |