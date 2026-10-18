# MediExplain — Master Team Plan

> **Background file.** This is the original week-by-week plan (written before the build). The build is finished; what to do now is in [12_What_Each_Person_Does_Now.md](12_What_Each_Person_Does_Now.md). The rules (§3), the contracts (§5), the report plan (§12) and the demo plan (§13) below still apply.

**Owner: medo** (Person 1). File-by-file ownership: see `OWNERS.md` at the repo root.

> One file to rule them all: who does what, how the pieces fit, how we merge them, and what we show each week. Every member also has their own file (`01` to `06`) with details, tips and "do not" lists.

---

## 0. How to use these files

1. Everyone reads **this file** first (20 minutes).
2. Then each person reads **their own file** and keeps it open while working.
3. Tick the boxes in your file as you go. On Friday, update the week table in section 8 of this file.
4. If something in your file conflicts with this file, this file wins. Ask Person 1.

---

## 1. The project in 5 lines

- **MediExplain** is a Telegram bot. A patient sends a photo or PDF of a prescription or lab report.
- n8n runs a chain of AI pieces: **Reader** (vision) → **Router** → **Pharmacist** or **Lab** (RAG agents) → **Safety** → **Writer** → **Voice**.
- The patient gets a short, safe explanation in English, as text and voice, plus the trend versus last time.
- It never diagnoses and never changes a dose.
- It covers the 4 graded techniques: prompt engineering, RAG, multi-agent, multimodality — all on n8n.

---

## 2. The team

| Person | Name | Role | Owns (main) | File |
| --- | --- | --- | --- | --- |
| 1 | medo | Integration lead | Servers, Telegram, MAIN workflow, Router, errors, README, merging | `01_Person1_Integration_Lead.md` |
| 2 | yassine | Vision and voice | Reader, Voice, extraction metrics, bad-photo + handwriting sets | `02_Person2_Vision_and_Voice.md` |
| 3 | ons | Drug RAG | openFDA corpus, chunking A vs B, Pharmacist agent | `03_Person3_Drug_RAG_Pharmacist.md` |
| 4 | asma | Lab RAG and history | MedlinePlus corpus, Lab agent, unit/range code, Postgres history | `04_Person4_Lab_RAG_and_History.md` |
| 5 | asma (also P4) | Prompts and safety | Prompt library, Safety, Writer, red-team set | `05_Person5_Prompts_and_Safety.md` |
| 6 | *unassigned* | Evaluation and report | Test documents, queries, metrics, baseline, report, demo | `06_Person6_Evaluation_and_Report.md` |

Only 5 people? See section 14.

---

## 3. Golden rules for everyone

1. **You edit only your own sub-workflows.** Only Person 1 edits MAIN.
2. **The JSON contracts (section 5) are frozen after week 1.** Changing one needs the whole team.
3. **No real patient data. Ever.** Only our synthetic documents.
4. **No secrets in Git** (API keys, bot token, passwords). Use `.env` and n8n credentials.
5. **Test with pinned data.** You don't need Telegram or other people's pieces to test yours.
6. **Every prompt version goes in `prompts/`** with its failure and fix (Person 5 checks).
7. **Never tune on the test set.** Improve on the dev set; measure on the test set at the end.
8. **Report failures honestly.** The brief gives credit for what did not work and why.
9. **Export your workflow to Git every Friday.**
10. **Everyone must be able to explain every part** — each owner presents their piece to the team once a week.

---

## 4. How the system is split

Each box is one n8n sub-workflow with one owner. MAIN calls them in this order.

| # | Sub-workflow | Owner | Receives | Gives |
| --- | --- | --- | --- | --- |
| 0 | `MAIN — MediExplain` | P1 | Telegram message | Telegram reply |
| 1 | `SW_Reader` | P2 | file (image/PDF) | contract A |
| 2 | `SW_Router` | P1 | A | contract R |
| 3a | `SW_Pharmacist` | P3 | A.drugs | contract B |
| 3b | `SW_Lab` (calls `SW_History`) | P4 | A.tests + user_hash + date | contract C |
| 4 | `SW_Safety` (pre-check) | P5 | route + B or C | contract S1 |
| 5 | `SW_Writer` | P5 | S1 (+ feedback) | contract W |
| 6 | `SW_Safety` (final check) | P5 | W + facts | contract S2 |
| 7 | `SW_Voice` | P2 | W.voice_script | audio file |
| — | `ING — Drugs` | P3 | manual click | Qdrant `drugs_fixed`, `drugs_sections` |
| — | `ING — Lab guides` | P4 | manual click | Qdrant `lab_guides` |
| — | `EVAL — Retrieval` | P6 | manual click | metrics file |
| — | `ERR — Error handler` | P1 | any failure | message to patient + log |

`SW_Safety` is **one** workflow called twice. MAIN sends `"mode": "pre"` (step 4) or `"mode": "final"` (step 6) so it knows which check to run. Of all these pieces, only the Pharmacist and the Lab part are true agents (the model chooses which tool to call); the rest are fixed workflow steps.

**Flow in MAIN:**
Telegram → download → Reader → Router →
`reject` → fixed "resend" message · `confirm` → fixed "please confirm" message ·
`prescription` → Pharmacist · `lab_report` → Lab →
Safety pre-check → Writer → Safety final (fail → back to Writer, max 2) → send text → Voice → send audio.

---

## 5. Data contracts (frozen after week 1)

**A — Reader output**
```json
{"doc_type_guess": "prescription | lab_report | other",
 "legibility": 0.9,
 "drugs": [{"name": "Amoxicillin", "strength": "500 mg", "dose": "1 capsule",
            "frequency": "TID", "duration": "7 days", "confidence": 0.95}],
 "tests": [{"name": "Potassium", "value": 6.8, "unit": "mmol/L",
            "ref_low": 3.5, "ref_high": 5.1, "printed_flag": "H", "confidence": 0.97}],
 "unreadable_fields": []}
```

**R — Router output**
```json
{"route": "prescription | lab_report | confirm | reject", "reason": "...", "ask_user": []}
```

**B — Pharmacist output**
```json
{"drugs": [{"name_on_doc": "Amoxicillin", "generic": "amoxicillin",
            "as_prescribed": "1 capsule 3 times a day for 7 days",
            "purpose": "...", "how_to_take": "...", "common_side_effects": ["..."],
            "warnings": ["..."], "found_in_db": true, "sources": ["indications_and_usage"]}],
 "interactions": [{"drugs": ["lisinopril", "ibuprofen"], "note": "...", "source": "lisinopril: drug_interactions"}]}
```

**C — Lab output**
```json
{"tests": [{"name_on_doc": "K", "test": "potassium", "value": 6.8, "unit": "mmol/L",
            "ref_low": 3.5, "ref_high": 5.1, "range_source": "printed | default",
            "status": "low | normal | high | critical_low | critical_high | unknown",
            "explanation": "...", "previous": {"value": 4.6, "unit": "mmol/L", "date": "2026-08-12"}}],
 "has_critical": true}
```

**S1 — Safety pre-check output**
```json
{"urgent": true, "urgent_lines": ["..."], "route": "lab_report", "facts": {}}
```

**W — Writer output**
```json
{"text": "HTML message, max ~180 words", "voice_script": "max ~60 seconds"}
```

**S2 — Safety final check output**
```json
{"pass": false, "failed_rules": [{"rule": "R2-no-diagnosis", "reason": "..."}]}
```

---

## 6. Shared setup

**Where n8n runs (Person 1 decides in week 1)**
- **Option A (recommended):** one small cloud server (VPS) with Docker, split the cost (a few dollars a month). Always on, stable address.
- **Option B:** Person 1's computer with Docker + Cloudflare Tunnel. Works only when that computer is on.
- **Option C:** n8n Cloud trial (check how long the trial lasts) — good for the final weeks and demo day.

Everyone gets an account on the shared n8n. You may also run n8n on your own laptop for experiments; when it works, copy your nodes (Ctrl+C) and paste them (Ctrl+V) into your sub-workflow on the shared n8n.

**Accounts and keys**
| What | Who | Note |
| --- | --- | --- |
| Gemini API key | each person | credential named `Gemini - <name>` (free-tier limits are per key) |
| Telegram bot | Person 1 only | others test with pinned data, no bot needed |
| openFDA API key | Person 3 | free, raises daily limit to 120,000 |
| OpenAI key (only if we use its TTS) | Person 2 | costs cents |
| Qdrant + Postgres | shared (P1 runs them) | same server as n8n |

**Repo structure**
```
mediexplain/
├── README.md                  (P1)
├── docker-compose.yml         (P1)
├── .env.example               (P1)  real .env is never committed
├── workflows/                 exported n8n JSON (each owner, every Friday)
├── prompts/                   one .md per prompt + LIBRARY.md (P5 + owners)
├── contracts/                 the JSON examples from section 5
├── data/
│   ├── drug_list.csv          (P3)
│   ├── brand_to_generic.csv   (P3)
│   ├── lab_tests.csv          (P4)
│   ├── default_ranges.csv     (P4)
│   └── critical_values.csv    (P4 + P5)
├── test_set/
│   ├── documents/             (P6 printed, P2 bad photos + handwriting)
│   ├── ground_truth/          (P6, P2)
│   ├── split.csv              (P6) dev / test
│   ├── queries.csv            (P6 + P4)
│   └── redteam.csv            (P5)
├── eval/
│   ├── retrieval/  extraction/  safety/  baseline/
└── report/                    (P6 + everyone)
```

**Git**
- One branch per person (`p2-reader`, `p3-pharmacist`, …). Person 1 merges into `main` every Friday.
- Export your workflow (⋯ → Download), save it in `workflows/` with a clear name, commit with a short message.

---

## 7. How we merge the pieces

We use a **"walking skeleton"**: the full system works from week 1 with fake pieces, and each person swaps their fake piece for the real one.

**Step 1 — Week 1: skeleton with stubs (Person 1)**
Person 1 creates MAIN and one **stub** per sub-workflow. A stub = trigger + Code node that returns the example JSON of its contract. Sending a photo to the bot already produces a (fake) answer.

**Step 2 — Weeks 2–3: each person builds their real piece**
- Build it in your own sub-workflow on the shared n8n (or on your laptop, then paste).
- Test it alone with **pinned data**: pin the example input on the trigger, run, check the output matches the contract.
- When it passes the handoff checklist, tell Person 1.

**Step 3 — Handoff checklist (every owner, before asking for a merge)**
- [ ] Input and output exactly match the contract (field names, types, allowed values).
- [ ] Tested with at least 3 pinned inputs, including one bad input (missing field, empty list).
- [ ] Errors are handled: retry on API calls, clean error output instead of a crash.
- [ ] Prompt version saved in `prompts/` with its card.
- [ ] Workflow exported to Git.
- [ ] Example input + expected output saved in `contracts/examples/<your piece>/`.

**Step 4 — Merge one piece at a time (Person 1, with the owner present)**
Order: Reader → Router → Pharmacist → Lab (+History) → Safety → Writer → Voice.
1. Point MAIN's Execute Workflow node to the real sub-workflow instead of the stub.
2. Run the 5 **smoke test** documents (from Person 6) end to end.
3. All 5 pass → keep it, merge the next piece. Something breaks → switch back to the stub, the owner fixes, try again.

**Step 5 — Week 4: full system tests**
- Run all 20 documents + red-team set end to end.
- Log every failure in a shared list: document, step that failed, owner, fixed yes/no.

**Who to call when MAIN breaks:** look at the n8n execution → find the first red node → its sub-workflow owner fixes it.

---

## 8. Week-by-week plan (all members)

### Week 1 — check-in: use case, roles, tool, first architecture
| Person | Tasks |
| --- | --- |
| P1 | Repo, docker-compose, shared n8n, public URL, Telegram bot, MAIN skeleton + 7 stubs |
| P2 | Gemini key, test Analyze Image on 3 docs, draft contract A, abbreviation list |
| P3 | Drug list, test openFDA queries, openFDA key |
| P4 | Lab test list + URLs, default ranges CSV, critical values (with P5) |
| P5 | Prompt card template, safety rules R1–R8 |
| P6 | Document templates, 10 prescriptions + 10 lab reports + 6 "other" images + ground truth, dev/test split |
| **All** | **1-hour meeting: freeze the contracts** |
| **Show** | Bot answering a photo, architecture diagram, roles, scope |

### Week 2 — check-in: corpus, chunking, first retrieval tests
| Person | Tasks |
| --- | --- |
| P1 | Database tables (with P4), `/start` + `/delete`, photo + PDF input, Router v1 |
| P2 | Reader v1 (simple), run on dev docs, first extraction metrics, failures → P5 |
| P3 | `ING — Drugs`, strategies A and B, brand-to-generic table, chunk counts |
| P4 | `ING — Lab guides`, 10 lab queries |
| P5 | Writer v1, judge v1, red-team set, first "before" cases |
| P6 | 40 queries, `EVAL — Retrieval`, results runs 1–4 (with P3) |
| **Show** | Retrieval results table, first extraction metrics |

### Week 3 — check-in: agents talking, prompts v1, multimodal working alone
| Person | Tasks |
| --- | --- |
| P1 | Router v2, confirm/reject replies, Safety↔Writer loop, error workflow, retries |
| P2 | Reader v2, bad-photo set, `SW_Voice` working alone |
| P3 | `SW_Pharmacist` agent with tools, interaction check |
| P4 | `SW_Lab` (units, ranges, critical, agent), `SW_History` |
| P5 | `SW_Safety`, `SW_Writer`, red-team run → first violation rate |
| P6 | Extraction script for P2, 5 smoke documents for P1, report skeleton |
| **All** | **Start merging (section 7)** |
| **Show** | One prescription photo → rough real answer; failure list |

### Week 4 — check-in: full integration, prompt iteration, error handling
| Person | Tasks |
| --- | --- |
| P1 | Merge all pieces, smoke tests, timing and LLM calls per run |
| P2 | Handwritten set, Reader v3, final extraction metrics, ablation |
| P3 | Score threshold, out-of-corpus tests, optional reranker |
| P4 | Trend message, unit tests, missing-range tests, `/delete` test |
| P5 | v2/v3 prompts for everyone, red-team rerun, before/after numbers |
| P6 | One-big-prompt baseline vs our system |
| **Show** | Full flow in Telegram with voice; before/after numbers |

### Week 5 — check-in: testing, report, rehearsal
| Person | Tasks |
| --- | --- |
| P1 | Final export, README tested on a clean machine, demo machine, report section 2 |
| P2 | Report section 5 |
| P3 | Report section 3 (drugs) |
| P4 | Report section 3 (lab) + privacy |
| P5 | Final prompt library, report section 4 + safety |
| P6 | Final metrics on the test set, report editing (≤ 8 pages), retrieval evaluation file, slides |
| **All** | **2 timed rehearsals, backup video, submit the day before the final session** |

---

## 9. Who waits for whom

| Needs | From | By |
| --- | --- | --- |
| Frozen contracts | everyone | end of week 1 |
| Test documents + ground truth | P6 → P2, all | end of week 1 |
| Drug and lab lists | P3, P4 → P6 (queries, documents) | middle of week 1 |
| Critical values | P4 + P5 | end of week 1 |
| Reader real output | P2 → P1 (Router tuning) | start of week 3 |
| Qdrant collections | P3, P4 → P6 (evaluation) | middle of week 2 |
| Reader failures | P2 → P5 (library) | end of week 2 |
| Smoke documents | P6 → P1 | start of week 3 |
| Report sections | all → P6 | middle of week 5 |

Everything else can run in parallel thanks to stubs and pinned data.

---

## 10. Weekly routine

- **Monday (30 min, online):** each person: done last week, plan this week, blocked by whom.
- **Before the check-in:** Person 6 collects one slide or screenshot per person into a short update.
- **Friday:** export workflows to Git; Person 1 merges branches; tick boxes in your file.
- **Once a week:** one owner explains their piece to the others (10 min) — this prepares everyone for the Q&A.

---

## 11. Deliverables and owners (due the day before the final session)

- [ ] Exported workflows + repo + README — **P1**
- [ ] Technical report, ≤ 8 pages — **P6** (edits), everyone writes
- [ ] Prompt library (separate file) — **P5**
- [ ] Retrieval evaluation (queries, results, comments) — **P6** with P3, P4

## 12. Report plan

| Section | Pages | Writer |
| --- | --- | --- |
| 1. Use case and scope | 0.5 | P6 |
| 2. Architecture and multi-agent design | 1.5 | P1 |
| 3. RAG: corpus, chunking, retrieval, evaluation | 2 | P3, P4, P6 |
| 4. Prompt engineering | 1.5 | P5 |
| 5. Multimodality | 1 | P2 |
| 6. Safety, privacy and limits (what failed) | 0.75 | P5, P4 |
| 7. Conclusion and future work | 0.75 | P6 |

## 13. Demo plan (15 min + 10 min questions)

| Minutes | Who | What |
| --- | --- | --- |
| 0:00–1:00 | P6 | Problem and idea |
| 1:00–3:00 | P1 | Architecture + live prescription photo, open the n8n execution |
| 3:00–4:30 | P2 | What the Reader extracted, voice message, handwriting → confirm |
| 4:30–6:30 | P3 | Pharmacist tool calls, RAG A vs B results |
| 6:30–8:30 | P4 | Critical potassium → urgent first, trend |
| 8:30–10:30 | P5 | Prompt before/after, red-team rate, live "double my dose?" test |
| 10:30–12:30 | P6 | Metrics, baseline vs our system, what failed |
| 12:30–14:00 | P1 | Limits and future work |
| 14:00–15:00 | — | Buffer |

Backup: recorded video + screenshots if the network or an API fails.

---

## 14. If you are only 5 people

Split Person 6's work like this:

| Person 6 task | Goes to |
| --- | --- |
| Test documents + ground truth, dev/test split | P2 (already makes the bad photos and handwriting) |
| 40 queries + `EVAL — Retrieval` | P3 (drug queries) and P4 (lab queries) |
| One-big-prompt baseline | P5 |
| Smoke documents, backup video | P1 |
| Report editing, slides, rehearsal timing | P5 |
| Report sections 1 and 7, demo opening and metrics | P1 (sections, opening) and P3 (metrics) |

## 15. Risks and what to do

| Risk | What to do |
| --- | --- |
| Handwriting reads badly | Measure and report it; the confirm path keeps it safe |
| Free-tier rate limits (HTTP 429) | Each person's own key, Wait nodes, retries |
| Telegram webhook breaks (URL changed) | Stable URL for demo day; deactivate/activate MAIN after a URL change |
| Someone falls behind | Their stub keeps the system working; Monday meeting moves help |
| Two people edit the same workflow | Golden rule 1; Person 1 restores from Git |
| Demo-day failure | Backup video + screenshots |
