# Prompt Library (index)

Owner: asma (Person 5). Every prompt version has one card in its own file (`READER.md`, `ROUTER.md`,
`PHARMACIST.md`, `LAB.md`, `WRITER.md`, `SAFETY_JUDGE.md`). **Never delete an old version**: the
before/after comparison needs the "before".

## Index

| Prompt | File | Versions | Before/after card with real data? |
| --- | --- | --- | --- |
| Reader | `READER.md` | v1–v3 | yes — v1 → v2 measured (extraction scorer, `eval/extraction/`); v3 (keys named in the prompt): usable key names 2/5 → 4/4, printed flag 0/5 → 4/4 (`eval/main/`) |
| Router | `ROUTER.md` | v1 | rules in code (no LLM); real failure cases recorded, 25 tests |
| Pharmacist | `PHARMACIST.md` | v1–v3 | yes — jargon 54 % → 10 %, label schedule leak 3/6 → 0/6 (`eval/pharmacist/`) |
| Lab | `LAB.md` | v1–v2 | yes — v1 → v2: explains the opposite direction 5/17 → 0/18, names cancers 4/17 → 0/18 (`eval/lab/`) |
| Writer | `WRITER.md` | v1–v7 | yes — v6 → v7: messages with a real safety violation 4/8 → 0/8 (`eval/safety/`) |
| Safety judge | `SAFETY_JUDGE.md` | v1–v8 | yes — v8: 15/15 verdicts, 0/5 false alarms (`eval/safety/`) |

*Index rows updated by medo (P1), 2026-10-18, from the cards themselves.*

## Card template (copy for every version)

```markdown
## READER-v2
- Agent / role: Reader - reads the image, returns contract A
- Technique: structured output (JSON schema), few-shot (1 example), guardrail ("null if unreadable")
- Settings: model <name>, temperature 0, max tokens 1500
- Prompt: <full text>
- Failure seen in v1: <test doc id> - input <...> - output <...> - why it is wrong
- Fix: <what changed>
- Result: invented values 4/10 -> 0/10 on the dev set      (REAL numbers only)
```

## Techniques to name

zero-shot, few-shot, chain-of-thought (short reasoning before the judge's verdict), structured
output, role prompting, guardrails, prompt chaining (the whole pipeline).
Temperature 0 for reading / judging, 0.3 for writing.
