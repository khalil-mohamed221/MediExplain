# Prompt Library (index)

Owner: asma (Person 5). Every prompt version has one card in its own file (`READER.md`, `ROUTER.md`,
`PHARMACIST.md`, `LAB.md`, `WRITER.md`, `SAFETY_JUDGE.md`). **Never delete an old version**: the
before/after comparison needs the "before".

## Index

| Prompt | File | Versions | Before/after card with real data? |
| --- | --- | --- | --- |
| Reader | `READER.md` | - | no |
| Router | `ROUTER.md` | - | no |
| Pharmacist | `PHARMACIST.md` | - | no |
| Lab | `LAB.md` | - | no |
| Writer | `WRITER.md` | - | no |
| Safety judge | `SAFETY_JUDGE.md` | - | no |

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
