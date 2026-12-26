# MediExplain

An assistant that explains a prescription or a lab report in plain English. It reads a photo or PDF and answers with text and a voice message. It never gives a diagnosis and never changes a dose.

**Five-person course project, ESPRIT, October 2026. Team lead: Mohamed Khalil.**

> This is a student project tested on synthetic documents. It is not a medical device. Do not use it for real medical decisions.

## How it works

```mermaid
flowchart LR
    A[Photo or PDF] --> B[Reader<br/>Gemini vision]
    B --> C{Router<br/>code only}
    C -- Unclear --> D[Fixed message]
    C -- Prescription --> E[Pharmacist agent<br/>RAG on FDA labels]
    C -- Lab report --> F[Lab agent<br/>RAG on MedlinePlus]
    E --> G[Writer]
    F --> G
    G <--> H[Safety check<br/>code rules + LLM judge]
    G --> I[Text and voice]
```

**Main design rule:** code decides everything that must be exact, such as units, ranges, critical values, doses and interactions. The language model only reads, explains and writes.

**Built with:** n8n, Gemini, Qdrant, PostgreSQL, Docker, Python and JavaScript

## Results

| Test | Result |
|---|---|
| Reading documents | 122 of 124 fields correct (98.4%) on 10 clean, printed, synthetic documents |
| Drug search, no filter | Correct passage first for 22 of 28 questions |
| Drug search, filtered by drug name | Correct passage first for 24 of 28 questions |

**Limits**

- The tests are small. Two more correct answers out of 28 show a direction, not proof.
- One value in the reading test was filled in when the reference answer was empty.
- Blurred photos and handwriting are harder than these clean documents.
- The pipeline ran end to end from a file to text and voice. A live test in Telegram was still open on 19 October 2026.

All results, saved runs and scoring commands are in [eval/README.md](eval/README.md).

## Quick start

You need Docker Desktop, Python 3.10+ and Node 20+.

```bash
cp .env.example .env                      # add your own keys, see SETUP.md
docker compose up -d                      # n8n, PostgreSQL and Qdrant
python scripts/dev/n8n_local_setup.py     # after creating the n8n owner account
python scripts/check_data.py
```

Then load the knowledge base and run the tests. [SETUP.md](SETUP.md) explains each step.

## Repository guide

| Path | Content |
|---|---|
| `workflows/` | n8n workflows and their JavaScript code |
| `prompts/` | Each prompt, the failure it fixed and the result |
| `data/` | Drug and lab tables, and the text used for search |
| `test_set/` | Synthetic documents, correct answers and test questions |
| `eval/` | Evaluation scripts, saved runs and results |
| `docs/` | [Project guide](docs/PROJECT_GUIDE.md) and [team notes](docs/TEAM_NOTES.md), including who built each part |
