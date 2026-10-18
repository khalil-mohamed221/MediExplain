# MediExplain — P6 Lab Workflows

## What this is

MediExplain is a Telegram bot that explains prescription/lab photos in plain English. P6 built the Lab RAG sub-workflows in n8n.

---

## Project structure

```
mediexplain/
├── docker-compose.yml           Postgres 17 + Qdrant (your own n8n connects here)
├── .env                       Credentials (never commit)
│
├── workflows/
│   ├── ING_Lab_guides.json    ING: load 171 MedlinePlus chunks into Qdrant (run once)
│   ├── SW_Lab.json            SW_Lab: lab result → Contract C (the main workflow)
│   └── code/
│       └── SW_Lab_rules.js    Rules engine (name norm, unit convert, critical, range)
│
├── contracts/examples/lab/
│   ├── input.json             Test input (Contract A)
│   └── expected_output.json   Expected output (Contract C)
│
├── data/
│   ├── corpus/lab_guides.jsonl   MedlinePlus content (171 chunks, 46 tests)
│   ├── lab_tests.csv          46 lab tests with aliases + units
│   ├── default_ranges.csv     Adult reference ranges per test + sex
│   ├── critical_values.csv    Critical thresholds (University of Iowa)
│   └── unit_conversions.csv  49 conversion rules
│
├── sql/init/
│   └── 01_mediexplain.sql    DB schema (users, documents, lab_results, prescriptions)
│
└── test_set/                  27 synthetic test documents + ground truth
```

---

## How to run

### 1. Start infrastructure

```bash
docker compose up -d
```

| Service | Port | Credentials |
|---|---|---|
| Postgres | localhost:5432 | user: `mediexplain` / pass: `MediExplain123` / DB: `mediexplain` |
| Qdrant | localhost:6333 | no auth |
| n8n | localhost:5678 | your own (already running) |

### 2. Serve the corpus file

```bash
cd data/corpus
python -m http.server 8765
```
Keep this terminal open.

### 3. Import workflows into n8n

1. Open **http://localhost:5678**
2. **Workflows** → **Import from JSON**
3. Import `workflows/ING_Lab_guides.json`
4. Import `workflows/SW_Lab.json`

### 4. Set your API keys in SW_Lab.json

Open `workflows/SW_Lab.json` and replace:
- `YOUR_GEMINI_EMBEDDING_KEY` — Google AI Studio key for Qdrant search
- `YOUR_GEMINI_LLM_KEY` — Google AI Studio key for explanation

In n8n, open each HTTP Request node and update the `key=` parameter in the URL.

### 5. Run ING (one time only)

1. Open **ING_Lab_guides** workflow
2. Click **Test workflow**
3. Verify: Qdrant dashboard at `http://localhost:6333/dashboard` → `lab_guides` → 171 points

### 6. Test SW_Lab

1. Open **SW_Lab** workflow
2. Pin the test input:
   ```json
   {"tests": [{"name": "K", "value": 6.8, "unit": "mmol/L",
               "ref_low": 3.5, "ref_high": 5.1}],
    "user_hash": "abc123", "doc_date": "2026-10-18"}
   ```
3. Click **Test workflow**
4. Expected: `"status": "critical_high"`, `"has_critical": true`

---

## What each workflow does

### ING_Lab_guides (run once)
```
Manual Trigger → Fetch JSONL → Parse → Embed (Gemini batch) → Build Batch → Qdrant Upsert
```

### SW_Lab (every lab result)
```
Trigger → Evaluate Tests → [Postgres Insert Doc] → [Qdrant Search] → LLM Explain → Contract C
                        ↑                                                        |
                        └────── Postgres Get Previous ←───────────────────────┘
```

Rules engine handles all math. LLM only generates the text explanation.

---

## Data contracts

**Contract A** (input):
```json
{"tests": [{"name": "K", "value": 6.8, "unit": "mmol/L",
            "ref_low": 3.5, "ref_high": 5.1}],
 "user_hash": "abc123", "doc_date": "2026-10-18"}
```

**Contract C** (output):
```json
{"tests": [{"name_on_doc": "K", "test": "potassium", "value": 6.8,
            "unit": "mmol/L", "ref_low": 3.5, "ref_high": 5.1,
            "status": "critical_high", "explanation": "...",
            "previous": {"value": 4.6, "unit": "mmol/L", "date": "2026-08-12"}}],
 "has_critical": true}
```

Status: `low`, `normal`, `high`, `critical_low`, `critical_high`, `unknown`

---

## Rules engine key rules

- **Numbers are never handled by the LLM** — Code node only
- **Printed range wins** over default range
- **Critical values** from `critical_values.csv` (University of Iowa), never guessed by LLM
- **Unit conversion** handled by `unit_conversions.csv` rules before comparison
- **No real patient data** — only synthetic documents in `test_set/`
- **No Telegram IDs stored** — only SHA256 hash of user ID in `users` table
