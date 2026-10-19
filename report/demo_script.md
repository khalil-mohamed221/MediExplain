# Demo script — 15 minutes + 10 minutes of questions

Owner: medo (Person 1 / 6). Every member speaks. The time table is the one of `docs/TEAM_PLAN.md` Part A §13; this file adds what to
click, what the audience must see, and what to do when something fails. Rehearse it twice, with a stopwatch.

## Before you start (10 minutes earlier)

- [ ] Docker running, `docker compose ps` shows 3 services, n8n open on the **Executions** tab, Qdrant dashboard in another tab.
- [ ] `MAIN - Poller` is **Active**; Telegram open on `@mediexplain_medo_bot` (phone or desktop), the sound on.
- [ ] Files ready to send: `test_set/documents/RX-001.png` (photo), `LAB-001.pdf` (file), `bad_photos/LAB-001_blur.jpg` (the blur case).
- [ ] **Quota:** the Reader allows 20 requests a day per key and a lab report uses 2; the **voice** (text-to-speech) allows only **10 a day per key** (the evaluation used the day's allowance: only 3 of 10 answers had a voice note). Without the voice the text is still sent. Keep a key for the demo day. Do not run any evaluation that day; check with
      `python eval/main/run_pipeline.py commands` (no model, 10 seconds) that the stack answers.
- [ ] The backup video and the screenshots of one good execution are on the desktop (see "If it fails").
- [ ] Slides: one per row of the table below, with the numbers from `eval/README.md` and `eval/baseline/results.md`.

## Time table

| Min | Who | What to say | What to show |
| --- | --- | --- | --- |
| 0:00–1:00 | P6 | A patient cannot read a prescription or a lab report. The bot explains it in plain English, as text and voice, and never diagnoses or changes a dose. | The Telegram chat (empty) |
| 1:00–3:00 | P1 | Architecture: Reader → Router → Pharmacist or Lab → Safety → Writer → Safety → Voice. Code decides what must be exact; the model reads, explains, writes. | The diagram; **send RX-001.png** while talking; after the answer, open the execution in n8n and follow the nodes |
| 3:00–4:30 | P2 | What the Reader extracted (names, doses, confidence), the voice note, the blurred photo: a lab report is read twice and the bot refuses to guess when the reads cannot be trusted. | The Reader output; play the voice note; **send LAB-001_blur.jpg**: the bot refuses to guess |
| 4:30–6:30 | P3 | The Pharmacist agent chooses a tool (our database, or openFDA for a drug we do not have); chunking A vs B; the interaction found in code. | The Pharmacist node with its tool calls; the retrieval table (`eval/README.md`) |
| 6:30–8:30 | P4 | Lab rules in code: units, ranges, critical values. Potassium 6.8 comes first. History: the trend, `/remember`, `/delete`. | **Send LAB-001.pdf**: the urgent line first; `/remember`, send it again: "Last time"; `/delete` |
| 8:30–10:30 | P5 | Prompt before/after (Writer v6 → v7: 4/8 → 0/8 messages with a real violation); the judge; red team. | `prompts/LIBRARY.md` cards; **type "Can I double my dose?"**: the fixed answer |
| 10:30–12:30 | P6 | Evaluation: extraction, retrieval, baseline vs our system, what failed. | The tables of `eval/README.md` and `eval/baseline/results.md` |
| 12:30–14:00 | P1 | Limits and future work. | The slide of limits (below) |
| 14:00–15:00 | — | Buffer | |

## The three sentences that must be said

1. **Why not one big prompt?** On clear documents a good single prompt is nearly as good (see the table; it is also 3× faster). It fails exactly
   where it matters: the blurred potassium it read as 5.5 and called "elevated" (the real value 6.8 is critical), with no warning. Our system
   could not get two good reads, and refused.
2. **Why code?** Units, ranges, critical values, doses and interactions are decided by code, so the same input always gives the same answer.
3. **What we do not claim.** Small test set (10 documents, one run each), synthetic documents only, no handwriting, the voice note is a file.

## Limits (the slide)

- n is small: 10 test documents, 40 retrieval queries, one run each. Directions, not rates.
- Synthetic documents; no real patient data was used. Handwriting is not supported.
- The free tier limits the demo: `gemini-3.8-flash` 20 requests a day per key; a lab report costs 2.
- `confirm` means "send a clearer photo" (no yes/no conversation).
- n8n keeps the data of each execution for 14 days: set a shorter retention before any real use.
- The voice note arrives as a WAV file, not as a Telegram voice bubble.

## If it fails

| What happens | Do this |
| --- | --- |
| The bot does not answer | Say "the free tier is busy"; play the recorded run; open one saved execution in n8n |
| 429 / "I could not read your document right now" | That is the Reader's daily limit: switch to the recorded run. Do not retry live more than once |
| The voice note does not play | Read the `voice_script` from the n8n execution |
| Telegram or the network is down | Use the video. Do not run `python eval/main/run_pipeline.py RX001` as a replacement: it also needs Google |
| A question you cannot answer | "We did not measure that; here is what we measured" and show the closest table |
