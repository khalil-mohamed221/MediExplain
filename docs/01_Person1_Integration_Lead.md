# Person 1 — Integration Lead

> **Background file.** This is the original week-by-week plan (written before the build). The build is finished; what to do now is in [12_What_Each_Person_Does_Now.md](12_What_Each_Person_Does_Now.md). The "Questions the jury may ask you" section below is still the best Q&A preparation.

**Owner: medo**

> **Your mission:** build the "road" everyone drives on. You set up the servers, the Telegram bot and the main n8n workflow, you own the Router, and in week 4 you connect everybody's pieces into one working system.

---

## 1. Your job in one minute

- You install and run the shared n8n server (with Qdrant and Postgres).
- You build the **main workflow**: it receives the Telegram message and calls every other piece in order.
- In week 1 you create **stubs**: fake versions of every piece that return example data. This way the whole system runs end to end from day one, and each teammate simply replaces their stub with the real thing.
- You own the **Router** (decides: prescription, lab report, confirm, reject).
- You own **error handling** and the **README**.
- You are the only person who edits the main workflow.

---

## 2. What you own

| Item | Where |
| --- | --- |
| `docker-compose.yml`, `.env.example`, `.gitignore` | repo root |
| `README.md` (how to install and run) | repo root |
| `MAIN — MediExplain` workflow | n8n |
| `SW_Router` sub-workflow + Router prompt | n8n + `prompts/ROUTER.md` |
| `ERR — Error handler` workflow | n8n |
| The stubs of every sub-workflow (week 1 only, then owners take over) | n8n |
| Telegram bot (token kept in `.env`, never in Git) | BotFather |
| Weekly export of all workflows to Git | `workflows/` |

---

## 3. What you receive and what you give

The main workflow passes data between sub-workflows using the **contracts** in the master plan (section 5). Your Router:

- **Receives** contract A (Reader output).
- **Gives** contract R:

```json
{"route": "prescription | lab_report | confirm | reject",
 "reason": "short text",
 "ask_user": ["Amoxicilin?"]}
```

Rule in code (not in the LLM):
- `reject` if `legibility < 0.5` or no drug and no test was found.
- `confirm` if any drug/test has `confidence < 0.7` → send the patient the list and ask "Is this correct? Reply YES or send a clearer photo."
- otherwise `prescription` or `lab_report` from the LLM classification.

---

## 4. Your tasks, in order

### Week 1 — check-in: use case, roles, tool, first architecture
- [ ] Create the GitHub repo with the folder structure from the master plan (section 6).
- [ ] Write `docker-compose.yml` with n8n + Postgres + Qdrant (template below). Start it.
- [ ] Choose where the shared n8n lives (VPS, your PC, or n8n Cloud — see section 6) and give everyone an account.
- [ ] Get a public HTTPS address (Cloudflare Tunnel or ngrok) so Telegram can reach n8n.
- [ ] Create the Telegram bot with @BotFather. Put the token in `.env` and in an n8n credential.
- [ ] Build `MAIN — MediExplain` skeleton: Telegram Trigger → download file → call 7 stub sub-workflows → reply "received" + the stub text.
- [ ] Create the 7 stubs (`SW_Reader`, `SW_Router`, `SW_Pharmacist`, `SW_Lab`, `SW_Safety`, `SW_Writer`, `SW_Voice`). Each stub = "When Executed by Another Workflow" trigger + a Code node returning the example JSON from the contracts.
- [ ] Agree the JSON contracts with the whole team (1-hour meeting). Freeze them.
- [ ] **Show at check-in:** bot receives a photo and answers; architecture diagram; roles.

### Week 2 — check-in: corpus, chunking, first retrieval tests
- [ ] Create the database `mediexplain` and the 4 tables (SQL is in Person 4's file; run it together with Person 4).
- [ ] Add `/start` (consent message) and `/delete` (delete the user's rows) branches.
- [ ] Handle both inputs: photo (take the largest size) and PDF document.
- [ ] Write `SW_Router` v1 (LLM classification + confidence rule in a Code node).
- [ ] Export all workflows to Git (every Friday from now on).

### Week 3 — check-in: agents talking, prompts v1, multimodal alone
- [ ] Router v2 using real Reader outputs from Person 2 (tune the thresholds on the dev documents).
- [ ] Build the `confirm` and `reject` replies (fixed text, no LLM).
- [ ] Build the Safety ↔ Writer loop in MAIN with a counter (max 2 rounds, then fallback message).
- [ ] Build `ERR — Error handler` (Error Trigger → message to the patient + log).
- [ ] Turn on "Retry On Fail" (3 tries, 5 s wait) on every node that calls an API.
- [ ] **Show at check-in:** a prescription photo going through the real Reader + Router and stubs for the rest.

### Week 4 — check-in: full integration, prompt iteration, error handling
- [ ] Merge the real sub-workflows one by one (merge plan in the master plan, section 7).
- [ ] After each merge, run the 5 "smoke test" documents end to end.
- [ ] Measure time per run (seconds) and number of LLM calls per run (for the report).
- [ ] **Show at check-in:** full flow in Telegram with text + voice.

### Week 5 — check-in: testing, report, rehearsal
- [ ] Export final workflows, write the README, test it on a clean machine with a teammate.
- [ ] Write report section 2 (architecture and multi-agent design, 1.5 pages).
- [ ] Record the backup demo video with Person 6.
- [ ] Prepare the demo machine (bot working, test documents on the phone).

---

## 5. Do NOT do this

- ❌ Do not let anyone else edit `MAIN`. They edit only their own sub-workflows.
- ❌ Do not put API keys or the bot token in Git or in screenshots. Use `.env` and n8n credentials.
- ❌ Do not change a JSON contract alone. A change needs the whole team to agree.
- ❌ Do not let the LLM decide reject/confirm. The confidence rule is code.
- ❌ Do not use n8n's "Simple Vector Store" for the final version (it is lost on restart).
- ❌ Do not merge two sub-workflows at the same time. One at a time, test, then the next.
- ❌ Do not use a random tunnel URL on demo day (it changes on restart and breaks Telegram).

---

## 6. Useful information

**docker-compose.yml (starting point):**

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: ${PG_USER}
      POSTGRES_PASSWORD: ${PG_PASSWORD}
      POSTGRES_DB: n8n
    volumes: [pg_data:/var/lib/postgresql/data]
  n8n:
    image: docker.n8n.io/n8nio/n8n   # pin a version tag once it works
    ports: ["5678:5678"]
    environment:
      - DB_TYPE=postgresdb
      - DB_POSTGRESDB_HOST=postgres
      - DB_POSTGRESDB_DATABASE=n8n
      - DB_POSTGRESDB_USER=${PG_USER}
      - DB_POSTGRESDB_PASSWORD=${PG_PASSWORD}
      - WEBHOOK_URL=https://${PUBLIC_HOST}/
      - GENERIC_TIMEZONE=Africa/Tunis
    volumes: [n8n_data:/home/node/.n8n]
    depends_on: [postgres]
  qdrant:
    image: qdrant/qdrant
    ports: ["6333:6333"]
    volumes: [qdrant_data:/qdrant/storage]
volumes: {pg_data: {}, n8n_data: {}, qdrant_data: {}}
```

**Telegram tips**
- The Telegram Trigger has an option "Download Images/Files": turn it on.
- A photo message contains several sizes; the **last** one is the biggest.
- Telegram compresses photos. Tell testers to send the document **as a file** for best quality (and test both).
- Send replies with parse mode **HTML** (simpler than MarkdownV2; escape `<`, `>`, `&`).
- A message is limited to 4,096 characters.
- One bot can send its messages to only **one** webhook. Only the shared n8n has the Telegram Trigger active. Teammates do **not** need their own bot: they test with pinned data.

**Public URL**
- `cloudflared tunnel --url http://localhost:5678` gives a free address, but it changes at every restart. After a change: update `WEBHOOK_URL`, restart n8n, deactivate/activate MAIN.
- For demo day, use a stable address (named Cloudflare tunnel with a domain, a VPS with a domain, or n8n Cloud).

**Sub-workflows**
- Start each sub-workflow with "When Executed by Another Workflow" (input mode: accept all data).
- In MAIN, call it with "Execute Workflow" → choose the workflow **from the list** (by name).
- The output of the sub-workflow's last node is what MAIN receives.
- To move nodes between two n8n instances: select the nodes, Ctrl+C, then Ctrl+V in the other instance. Safer than importing whole files.

**Exporting to Git**
- In the UI: open the workflow → ⋯ → Download. Or with the CLI:
  `docker compose exec n8n n8n export:workflow --all --separate --output=/home/node/.n8n/exports`
- Exported workflows contain no secrets if you use credentials, but check before committing.

**Error handling**
- In each workflow's settings, set the Error Workflow to `ERR — Error handler`.
- Free-tier APIs return HTTP 429 when you go too fast: retries + a Wait node fix it.

---

## 7. "Done" means

- [ ] Anyone can clone the repo, follow the README and get the bot running in under 30 minutes.
- [ ] MAIN never crashes silently: every failure sends the patient a message.
- [ ] The 20 test documents all go through end to end.

---

## 8. Your part in the report and the demo

- **Report:** section 2, architecture and multi-agent design (1.5 pages): diagram, sub-workflow list, chosen pattern, why not one big prompt (use Person 6's baseline numbers).
- **Demo:** minutes 1–3 (architecture + live prescription photo, open the n8n execution) and minutes 12:30–14 (limits and future work).

## 9. Questions the jury may ask you

- Why n8n and not Python? → triggerable, visual, required by the brief; each agent is visible as a sub-workflow.
- What happens if the LLM API is down? → retries, then the error workflow tells the patient.
- Is this a workflow or an agent? → workflow on purpose (steps never change); the Pharmacist and Lab parts are agents (they choose tools).
- How long does one run take, and how much does it cost?

## 10. Who you work with

- **Everyone** gives you their finished sub-workflow (handoff checklist in the master plan).
- **Person 2:** Reader output feeds your Router.
- **Person 4:** database tables.
- **Person 6:** smoke tests, backup video.
