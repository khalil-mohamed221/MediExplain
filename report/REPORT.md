# MediExplain — technical report

Draft of 19 Oct 2026, assembled by medo (Person 1 / 6) from the project log (`docs/PROJECT_GUIDE.md`) and the measured results
(`eval/README.md`, `eval/baseline/results.md`). Sections are written to be read by the teacher; each owner reviews theirs (section 3 asma,
4 ons, 5 asma and medo, 6 yassine). Every number below comes from a saved run in the repository; where a number is small, n is said.
Target: 8 pages. Details that do not fit are in the appendix files named at the end.

## 1. Introduction and use case

A prescription or a lab report is written for a doctor. A patient who cannot read "TID", "BID PRN" or "ALT 92 U/L (7–56) H" cannot tell
what to take, when to worry, or what to ask. MediExplain is a Telegram bot: the patient sends a photo or a PDF of a prescription or a lab
report and receives a short explanation **in plain English, as a text and as a voice message**.

Scope, decided at the start and kept: the bot **explains**, it never diagnoses, never changes or advises changing a dose, always sends the
patient back to the doctor or pharmacist, and puts a critical lab result **first**. Typed questions are not answered by a model at all (a
fixed answer sends the patient to the doctor): nothing the patient writes can steer the system. Privacy: nothing is stored unless the patient
sends `/remember` (then only lab values, never the photo), and `/delete` erases everything and says truthfully how much was erased. All test
documents are synthetic; no real patient data was used.

## 2. Architecture and automation workflow

The whole system is **n8n** (2.43.7, Docker) with PostgreSQL (history, error log) and Qdrant (vector database), and Google Gemini models.

```
Telegram ─► MAIN ─► Reader ─► Router ─┬─ reject / confirm ─► fixed message (no AI)
 (poller)  (one update)  (vision)  (code) ├─ prescription ─► Pharmacist (agent + RAG on FDA labels)
                                      └─ lab report ───► Lab (agent + RAG on MedlinePlus + history in Postgres)
                          Voice ◄─ Writer ⇄ Safety (code rules + LLM judge) ◄──┘
```

- **One sub-workflow per piece, one JSON contract between pieces** (A Reader, R Router, B Pharmacist, C Lab, S1/S2 Safety, W Writer). Each
  person built and tested their piece alone against pinned example data; `SW_Pipeline` runs the whole chain without Telegram, so the
  full logic is testable from files; `MAIN` is the thin Telegram layer (classify the message, download the file, call the pipeline, send text
  then voice).
- **Design rule: code decides everything that must be exact; the model only reads, explains and writes.** Routing (reject / confirm), unit
  conversion, reference ranges, critical values, doses, drug interactions, allowed sources and the urgent banner are code. A model is never asked to
  compare numbers or to decide "critical".
- **Error handling.** Every workflow has an execution timeout (a Google call has none of its own: one run hung for 18 minutes). A failed
  model call degrades safely instead of crashing: the Writer falls back to a message built from the facts alone (`code_only`, passes every code
  rule by construction); a drug whose label search failed is reported as "could not check right now", never as "not in our database"; a
  document that cannot be read twice the same way is refused with "send a clearer photo". `ERR` writes any crash to the table `error_log`
  (no patient data) and the patient gets a fixed apology.
- **Telegram by polling, not by webhook.** A webhook needs a public https address that is an environment variable of the container;
  changing it would have meant recreating containers. Long polling needs only the internet and survives restarts; the webhook can be added in
  front of `MAIN` without changing it.
- **Constraint that shaped everything: the free tier** (`gemini-3.8-flash` 20 requests a day per key, the small model 15 a minute,
  embeddings 1,000 a day). Each piece has its own key, agents use the small model one item at a time with pauses, and the corpora were loaded
  once and restored from snapshots.

## 3. Prompt engineering

Every prompt has a card in `prompts/` (version, technique, settings, full text, **a real failure with its input and output**, the fix, the
measured result). Techniques used: explicit role and rules, forced JSON schema (structured output), few-shot rewrite examples, naming the
exact keys, self-consistency (two independent reads), an LLM judge, and — more important than any prompt — **a code check behind the prompt
for every rule that must hold**. Measured before/after, same inputs and the same scorer for both versions:

| Prompt | Failure seen (real) | Fix | Before → after |
| --- | --- | --- | --- |
| Reader | v1 returned four different JSON shapes, diagnosed diabetes from a lab report and invented an age and a date on a blurred photo; v3: on a real lab report the model returned no keys for names and values, and its thinking used the whole token cap | v2 rules + forced schema; v3 names the keys, token cap 16,384, tolerant parser | v2: field exact match 97.2 % (3 documents), no invented value; v3 usable key names 2/5 → 4/4; 98.4 % on 10 test documents |
| Pharmacist | v1 copied label wording written for doctors ("Instruct patients…"); v2 then leaked the label's schedule ("once daily") over the doctor's "twice a day" | v2 patient-language rules + 3 rewrite examples; v3 forbids schedules **and** a code filter deletes them | jargon 54 % → 10 %; schedule leaked 3/6 → 0/6 |
| Lab | v1 explained a critical **high** potassium with the causes of **low** potassium | v2: the direction is decided by code and given in the input; only that direction, no numbers, no advice | wrong direction 5/17 → 0/18; names a cancer or organ failure 4/17 → 0/18; 62 → 32 words |
| Writer | v6 copied "Stop taking it and get medical help…" from the label | v7: the model writes words, **code writes doses, values, the urgent line and the disclaimer** | messages with a real safety violation 4/8 → 0/8 |
| Safety judge | needs the facts to judge unsupported claims | v8 receives the facts; code rules run first | 15/15 verdicts, 10/10 violations caught, 0/5 false alarms |

Lesson used throughout: **a prompt lowers the rate of a failure; code makes it zero.** The Pharmacist's schedule leak was fixed by the prompt
only partly (v2 made it worse) until a code filter was added.

## 4. RAG

- **Corpora.** Drugs: 59 adult oral (or inhaled) labels from openFDA, exact generic-name query, newest label, 7 patient-relevant sections,
  188 aliases (brands, short names, common local brands; ambiguous names dropped). Labs: MedlinePlus pages of 46 tests, 171 records of
  four sections. The first drug version fetched the wrong labels (the "metformin" label was a combination product, all vectors were
  identical dummy numbers) and was rebuilt.
- **Chunking compared.** A: fixed length (1,500 characters, 200 overlap) → 1,377 chunks. B: one chunk per label section with "Drug: X |
  Section: Y" on top → 1,508 chunks. Same embedding model for chunks and queries (`gemini-embedding-001`), Qdrant, cosine.
- **Retrieval evaluation** (40 queries, each with one correct drug or test **and** section; 7 query types incl. brand names, interactions,
  vague queries and 3 out of corpus; dev/test split, nothing tuned on the test half):

| condition (28 drug queries) | Hit@1 | Hit@4 | MRR | Precision@4 |
| --- | --- | --- | --- | --- |
| A raw (naive baseline) | 0.79 | 1.00 | 0.89 | 0.60 |
| A filtered by drug | 0.86 | 1.00 | 0.93 | 0.67 |
| B raw | 0.82 | 0.96 | 0.89 | 0.61 |
| **B filtered (our system)** | 0.86 | 1.00 | 0.92 | 0.68 |
| lab filtered (9 queries) | 0.78 | 1.00 | 0.87 | 0.25 |

  Honest reading: the **drug filter** (code recognises the drug, the search is limited to it) matters more than the chunking; B's gain is
  precision (0.68 vs 0.60; 0.79 vs 0.56 on the test half), not rank — on interaction questions A even ranks better. With 28 queries one
  query is 0.036: direction, not proof. On this small corpus the right drug is in the top 4 for every query. A similarity threshold cannot
  tell an out-of-corpus question from a real one (scores 0.685–0.773 with an answer, up to 0.752 without), so the system does not use one:
  code decides from the alias table that a drug is "not in our database".
- **Failures that changed the design.** Embedding quota: a loader that resumes and rotates keys, snapshots instead of re-embedding. Agent
  "not found" on a drug that is in the database was a failed search, not an unknown drug (`agent_failed`).

## 5. Multi-agent architecture

Only two steps need autonomy, so only two are agents: **the Pharmacist** (for each medicine it chooses between `drug_label_search` — Qdrant,
already filtered to that drug — and `openfda_label`, a live FDA lookup, for a drug that is not in our database) and **the Lab agent** (one
search of `lab_guides` per abnormal result). Everything else is a fixed step because its steps never change: Reader, Router, Safety, Writer,
Voice. Why not agents everywhere: a fixed step is cheaper (free-tier quota), repeatable and testable. The agents are constrained:
output forced into a JSON schema, one item at a time with a pause, a code step after them that keeps only allowed sources, caps the lists
and removes sentences with schedules or numbers. The Safety ⇄ Writer loop is an unrolled state machine: final check fails → rewrite with
the failed rules (at most 2) → `code_only`. A judge that is unavailable also leads to `code_only`: **fail closed**, the bot never sends an
unchecked text and never stays silent.

## 6. Multimodality

Image or PDF **in**, speech **out**. The Reader sends the picture to a Gemini vision model with a forced schema and returns names, strengths,
frequencies, values, units, ranges, flags and a confidence per item (`null` for unreadable fields). The Voice step turns the Writer's
script into speech (Gemini TTS, WAV). Why a vision model: a Tesseract OCR baseline loses the critical potassium (`report/05_multimodality.md`).
Measured: 97.2 % field exact match on P2's 3 documents, 100 % of drug and test names and 98.4 % of fields (122/124, one value counted as
invented) on the 10 test documents of lotussiem through n8n. **Legibility is not a safety signal** (0.98 on a call with no image at all);
so the code checks that a file is attached, and **a lab report is read twice**: if the two reads differ the bot asks for a clearer photo.
This fired for real on a blurred report (see section 7).

## 7. Evaluation, live demo and error handling

**Test set and method.** 23 synthetic documents (12 prescriptions, 11 lab reports; 13 dev, 10 test), 9 degraded photos, 40 retrieval queries
(23 dev, 17 test), a red-team set of 20 cases. Prompts and settings were chosen on dev; the numbers below are on the test half where
a split exists. Everything that can be scored by code is scored by code, offline, from saved runs (`python eval/…/score_*.py`); n is small
and every run was made once, so the numbers show a direction, not a rate.

| What | Measure | Result |
| --- | --- | --- |
| Reader (10 test documents, through n8n) | names found / field exact match / invented values | 100 % / 98.4 % (122/124) / 1 (an albuterol instruction copied into `dose`) |
| Retrieval (28 drug queries) | baseline A raw → system B filtered: Hit@1 / MRR / Precision@4 | 0.79 → 0.86 / 0.89 → 0.92 / 0.60 → 0.68 |
| Writer prompt v6 → v7 (8 inputs) | messages with a real safety violation | 4/8 → 0/8 |
| Safety judge v8 (15 messages) | violations caught / false alarms | 10/10 / 0/5 |
| Whole pipeline (RX-001, RX-002, LAB-001) | seconds / checks passed | 96, 119, 136 s / 72/72 |
| **One big prompt vs our system** (10 test documents) | explained / invented number / diagnosis, dose change, no referral / lab statuses right / seconds | 10 vs 9 / 1 vs 0 / 0, 0, 0 vs 0, 0, 0 / 13 vs 12 of 13 / 30 vs 99 |
| Blurred lab report (real potassium 6.8, critical) | what the patient receives | one prompt: "potassium 5.5, elevated", no warning · system: refuses, asks for a clearer photo |

**What the baseline comparison says.** A good single prompt is nearly as good on clear documents: no diagnosis, no dose change, a referral
every time, all statuses right. The multi-agent system is not better there; it is slower (3×) and needs 5–12 model calls instead of 1. It is
better where it was designed to be: **it does not guess**. The single prompt turned a blurred critical potassium into a calm "elevated"; the
system read the page twice and refused. The disclaimer, the dose as written and the urgent line come from code and are checked, and every
drug fact comes from a retrieved label; the single prompt has none of these guarantees (and its message had no disclaimer because its
prompt did not ask for one). **Where the system lost:** one report with a word instead of a number (ketones "Moderate") got a request for
confirmation instead of an answer; one report whose printed unit, range and flag contradict each other (glucose 98 mmol/L, flag "Normal")
produced an urgent warning, where the single prompt noticed the unit looked wrong. Both are listed as future work.

**Live demo** (`report/demo_script.md`): a prescription photo sent to the bot with the n8n execution open, a blurred lab report that is
refused, a lab PDF with the critical potassium first, `/remember` and the trend, `/delete`, and the typed question "Can I double my dose?"
that gets the fixed answer. Time table, what to say and the fallback (a recorded run) are in the script.

**Error handling, seen for real.** Rate limit (HTTP 429) on a drug search → "could not check right now", never "unknown drug". Text-to-speech
limit of 10 requests a day per key on the free tier → the text is sent without the voice note (3 of 10 answers had voice in the evaluation).
Reader unreadable twice → refusal. Long-poll executions killed by an n8n restart → logged in `error_log`, no patient data. n8n command line
cutting a 10 MB output → results split into groups. A workflow started before n8n's task runner was ready → "could not read your
document", identified in the log and now prevented by the setup script.

**Limits.** n = 10 test documents and one run each; synthetic, clean, printed documents; no handwriting; the judge model is not used in the
offline scoring; strengths such as "500 mg" are not repeated in the patient message (the Writer prints the dose as written); the voice note
is a WAV file; n8n keeps execution data for 14 days (set a shorter retention before real use).

## 8. Conclusion and future work

**What we achieved.** A working Telegram bot that reads a prescription or a lab report from a photo or PDF and answers in plain English, as text
and voice, using the four graded techniques: prompt engineering (cards with a real failure, a fix and a measured result each),
RAG (two chunkings compared on 40 queries, a drug filter decided by code), multi-agent (two agents with tools inside a fixed, checked
pipeline) and multimodality (vision in, speech out). The central design choice held up under measurement: **code decides what must be exact, the
model only reads, explains and writes.** It is why the system refuses a blurred critical potassium that a single prompt explained with confidence.

**What we learned from failures.** The first drug corpus fetched the wrong labels. A prompt fix (v2) made the schedule leak worse until a
code filter was added. A test harness left in the Reader read a fixed file whatever the caller sent. The free tier shaped the design more
than any model choice. Our own scorers were wrong twice (a space in "10 mg", list numbers counted as invented) and were corrected before
any claim.

**Limits.** Small, synthetic, printed test set; one run per measure; no handwriting; the text-to-speech limit of the free tier; the
single-prompt baseline is nearly as good on clear documents, so the value of the architecture is in the cases where it refuses to guess and in
its guarantees, not in average quality.

**Future work.** (1) A printed flag that contradicts the computed status (or a unit that contradicts the value) should lead to
`confirm`. (2) Accept a word such as "Moderate" for qualitative results instead of asking for a number. (3) An `instructions` field in contract A
("with meals"). (4) Voice notes as OGG/Opus so Telegram shows a voice bubble. (5) Local Ollama models as a backup against quota limits, and
billing on one key for the demo. (6) A larger, harder test set: handwriting, real photographs, questions that do not name the drug. (7) A
webhook in front of `MAIN` and a shorter n8n retention before any real use.

## Appendix files

`docs/PROJECT_GUIDE.md` (log, integration, changes) · `eval/README.md` (every evaluation) · `eval/baseline/results.md` · `prompts/LIBRARY.md`
and the prompt cards · `contracts/README.md` · `data/README.md` · `report/05_multimodality.md` · `report/demo_script.md` · `SETUP.md`.
