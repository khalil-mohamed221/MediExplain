"""Build workflows/SW_History.json, workflows/SW_Lab.json and workflows/eval/EVAL_Lab_v1.json (Person 4's pieces,
built by medo from P4's rules and asma's / mohamedaziz's drafts).

Parts: workflows/code/SW_Lab_*.js, workflows/code/SW_History_*.js, P4's rules file workflows/code/SW_Lab_rules.js
(pasted UNCHANGED as the "Lab rules" node; its functions are also pasted above "Contract C" so there is one copy of
the unit-conversion table), the agent prompt = latest ```text block of prompts/LAB.md. EVAL_Lab_v1 runs asma's
LAB-v1 prompt (the "before") through the same workflow. Re-run after changing any of them.

Usage:  python scripts/lab/build_sw_lab.py
Then:   python scripts/dev/n8n_local_setup.py   Tests: node scripts/lab/test_sw_lab.js
"""
import json
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "workflows" / "code"
# Free tier (measured 18 Oct): gemini-3.5-flash-lite = 15 requests/minute (3.8-flash: 20/day, used by the Reader).
MODEL = "models/gemini-3.5-flash-lite"
QDRANT_COLLECTION = "lab_guides"
# One credential per Gemini key (= per Google project = per quota). Lab uses key 3 for chat and embeddings.
GEMINI = {"googlePalmApi": {"id": "geminiKey3", "name": "Gemini - key 3"}}
QDRANT = {"qdrantApi": {"id": "qdrantCredential", "name": "Qdrant - local"}}
POSTGRES = {"postgres": {"id": "postgresMediexplain", "name": "Postgres - mediexplain"}}
HISTORY_ID = "swHistory"      # fixed id given by scripts/dev/n8n_local_setup.py

AGENT_SCHEMA = {
    "type": "object",
    "properties": {"found": {"type": "boolean"}, "explanation": {"type": "string"}},
    "required": ["found", "explanation"],
}

# ---- SQL: always parameters ($1, $2 ...), never values pasted into the text ----
SQL_CONSENT = ("INSERT INTO users (user_hash, consent) VALUES ($1, true) "
               "ON CONFLICT (user_hash) DO UPDATE SET consent = true RETURNING user_hash")
# Deleting the user removes documents and lab_results too (ON DELETE CASCADE); the explicit CTE only counts them.
SQL_DELETE = ("WITH d AS (DELETE FROM documents WHERE user_hash = $1 RETURNING id), "
              "u AS (DELETE FROM users WHERE user_hash = $1 RETURNING user_hash) "
              "SELECT (SELECT count(*) FROM d)::int AS deleted_documents, (SELECT count(*) FROM u)::int AS deleted_user")
# Most recent earlier value of each test (not after this document's date): value_std is in the canonical unit.
SQL_PREVIOUS = ("SELECT DISTINCT ON (r.test) r.test, r.value_std, r.unit_std, to_char(d.doc_date, 'YYYY-MM-DD') AS doc_date "
                "FROM lab_results r JOIN documents d ON d.id = r.document_id "
                "WHERE d.user_hash = $1 AND d.doc_date <= $3::date AND r.value_std IS NOT NULL "
                "AND r.test = ANY (ARRAY(SELECT jsonb_array_elements_text($2::jsonb))) "
                "ORDER BY r.test, d.doc_date DESC, d.received_at DESC")
# One statement: only a user who gave consent gets a document; no consent = zero rows stored.
SQL_SAVE = ("WITH u AS (SELECT user_hash FROM users WHERE user_hash = $1 AND consent), "
            "d AS (INSERT INTO documents (user_hash, doc_type, doc_date) SELECT user_hash, 'lab_report', $2::date FROM u RETURNING id), "
            "r AS (INSERT INTO lab_results (document_id, test, value, unit, ref_low, ref_high, status, value_std, unit_std) "
            "SELECT d.id, t->>'test', (t->>'value')::numeric, t->>'unit', (t->>'ref_low')::numeric, (t->>'ref_high')::numeric, "
            "t->>'status', (t->>'value_std')::numeric, t->>'unit_std' FROM d, jsonb_array_elements($3::jsonb) t RETURNING 1) "
            "SELECT (SELECT id FROM d) AS document_id, (SELECT count(*) FROM r)::int AS rows_saved")
REQ = "$('History request').first().json"


def card_text(version=None):
    """Prompt text of prompts/LAB.md: the latest ```text block, or (version 'v1') asma's unfenced LAB-v1 prompt."""
    text = (ROOT / "prompts" / "LAB.md").read_text(encoding="utf-8")
    if version == "v1":
        m = re.search(r"## LAB-v1.*?- Prompt:\s*\n(.*?)\n- Failure seen", text, flags=re.S)
        return m.group(1).strip()
    blocks = re.findall(r"```text\n(.*?)```", text, flags=re.S)
    return (blocks[-1] if blocks else card_text("v1")).strip()


def code(name):
    return (CODE / name).read_text(encoding="utf-8")


class Builder:
    def __init__(self, name):
        self.name, self.nodes, self.conns = name, [], {}

    def node(self, name, type_, version, pos, params, **extra):
        # n8n stores node ids in varchar(36): use a UUID (a longer id breaks publishing, seen 18 Oct).
        self.nodes.append({"parameters": params, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"mediexplain/{self.name}/{name}")),
                           "name": name, "type": type_, "typeVersion": version, "position": pos, **extra})

    def code(self, name, pos, source):
        self.node(name, "n8n-nodes-base.code", 2, pos, {"jsCode": source})

    def trigger(self):
        self.node("When Executed by Another Workflow", "n8n-nodes-base.executeWorkflowTrigger", 1.1, [0, 0],
                  {"inputSource": "passthrough"})

    def if_true(self, name, pos, expr):
        self.node(name, "n8n-nodes-base.if", 2.2, pos, {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                "conditions": [{"id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"mediexplain/{self.name}/{name}/c")),
                                "leftValue": expr, "rightValue": True,
                                "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                "combinator": "and"},
            "options": {}})

    def sql(self, name, pos, query, params_expr):
        # alwaysOutputData: a lookup that finds nothing must still pass an (empty) item on.
        self.node(name, "n8n-nodes-base.postgres", 2.6, pos,
                  {"resource": "database", "operation": "executeQuery", "query": query,
                   "options": {"queryReplacement": params_expr}},
                  credentials=POSTGRES, alwaysOutputData=True)

    def link(self, a, b, kind="main", index=0):
        self.conns.setdefault(a, {}).setdefault(kind, [])
        while len(self.conns[a][kind]) <= index:
            self.conns[a][kind].append([])
        self.conns[a][kind][index].append({"node": b, "type": kind, "index": 0})

    def write(self, rel, timeout=600):
        wf = {"name": self.name, "nodes": self.nodes, "pinData": {}, "connections": self.conns, "active": False,
              # A Google call has no timeout of its own (one run hung 18 min): fail cleanly instead.
              "settings": {"executionOrder": "v1", "executionTimeout": timeout}, "tags": []}
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(wf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print("wrote", rel)


def build_history():
    h = Builder("SW_History")
    h.trigger()
    h.code("History request", [220, 0], code("SW_History_request.js"))
    h.if_true("Valid request?", [440, 0], "={{ $json._valid === true }}")
    h.code("Bad request", [660, -240], code("SW_History_bad_request.js"))
    h.if_true("Consent?", [660, 0], "={{ $json.mode === 'consent' }}")
    h.sql("Consent", [880, -160], SQL_CONSENT, "={{ [ $json.user_hash ] }}")
    h.code("Consent result", [1100, -160], code("SW_History_consent_result.js"))
    h.if_true("Delete?", [880, 60], "={{ $json.mode === 'delete' }}")
    h.sql("Delete", [1100, -20], SQL_DELETE, "={{ [ $json.user_hash ] }}")
    h.code("Delete result", [1320, -20], code("SW_History_delete_result.js"))
    h.sql("Previous values", [1100, 160], SQL_PREVIOUS, "={{ [ $json.user_hash, JSON.stringify($json.test_keys), $json.doc_date ] }}")
    h.code("Collect previous", [1320, 160], code("SW_History_previous.js"))
    h.sql("Save results", [1540, 160], SQL_SAVE,
          "={{ [ " + REQ + ".user_hash, " + REQ + ".doc_date, " + REQ + ".tests_json ] }}")
    h.code("Record result", [1760, 160], code("SW_History_record_result.js"))
    h.link("When Executed by Another Workflow", "History request")
    h.link("History request", "Valid request?")
    h.link("Valid request?", "Consent?", index=0)
    h.link("Valid request?", "Bad request", index=1)
    h.link("Consent?", "Consent", index=0)
    h.link("Consent?", "Delete?", index=1)
    h.link("Consent", "Consent result")
    h.link("Delete?", "Delete", index=0)
    h.link("Delete?", "Previous values", index=1)
    h.link("Delete", "Delete result")
    h.link("Previous values", "Collect previous")
    h.link("Collect previous", "Save results")
    h.link("Save results", "Record result")
    h.write("workflows/SW_History.json", timeout=60)


def build_lab(name, rel, prompt_version=None):
    rules = code("SW_Lab_rules.js")
    lib = rules.split("// ---- n8n entry point")[0]          # functions + tables only, no $input
    b = Builder(name)
    b.trigger()
    b.code("Split tests", [220, 0], code("SW_Lab_split.js"))
    b.if_true("Any test?", [440, 0], "={{ $json.no_tests !== true }}")
    b.code("Empty contract C", [660, -240], code("SW_Lab_empty.js"))
    b.code("Lab rules", [660, 0], rules)                        # P4's file, byte for byte
    b.code("Pick abnormal", [880, 0], code("SW_Lab_pick.js"))
    b.if_true("Anything to explain?", [1100, 0], "={{ $json.none !== true }}")
    b.code("No explanations", [1320, -240], code("SW_Lab_none.js"))
    # One result at a time + a pause: free tier gemini-3.5-flash-lite = 15 requests/minute, ~3 per result.
    b.node("Each result", "n8n-nodes-base.splitInBatches", 3, [1320, 60], {"batchSize": 1, "options": {}})
    b.node("Pause", "n8n-nodes-base.wait", 1.1, [1760, 260], {"amount": 10, "unit": "seconds"})
    b.node("Lab agent", "@n8n/n8n-nodes-langchain.agent", 3.1, [1540, 60], {
        "promptType": "define",
        "text": "={{ JSON.stringify({ test: $json.test, name_on_doc: $json.name_on_doc, result: $json.direction }) }}",
        "hasOutputParser": True,
        # NO "batching" option (it made the Pharmacist agent loop). A 429 is retried after 20 s.
        "options": {"systemMessage": card_text(prompt_version), "maxIterations": 5}},
        onError="continueRegularOutput", retryOnFail=True, maxTries=3, waitBetweenTries=20000)
    b.node("Gemini chat", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1, [1360, 300],
           # 8192: flash models spend output tokens on thinking; 2048 cut the JSON answer (seen 18 Oct).
           {"modelName": MODEL, "options": {"temperature": 0, "maxOutputTokens": 8192}}, credentials=GEMINI)
    b.node("lab_guide_search", "@n8n/n8n-nodes-langchain.vectorStoreQdrant", 1.3, [1540, 300], {
        "mode": "retrieve-as-tool",
        "toolDescription": "Search the MedlinePlus guide of the lab test you are explaining (already filtered to it). "
                           "Input: a short question, e.g. 'what can a high result mean'. Returns passages of the guide.",
        "qdrantCollection": {"__rl": True, "value": QDRANT_COLLECTION, "mode": "id"},
        "topK": 4,
        "options": {"searchFilterJson": "={{ JSON.stringify({ must: [{ key: 'metadata.test_name', match: { value: $json.test } }] }) }}"}},
        credentials=QDRANT)
    b.node("Gemini embeddings", "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini", 1, [1540, 500],
           {"modelName": "models/gemini-embedding-001"}, credentials=GEMINI)
    b.node("Explanation schema", "@n8n/n8n-nodes-langchain.outputParserStructured", 1.3, [1760, 300],
           {"schemaType": "manual", "inputSchema": json.dumps(AGENT_SCHEMA, indent=2)})
    b.code("Collect explanations", [1760, 60], code("SW_Lab_collect.js"))
    b.code("History payload", [1980, 0], code("SW_Lab_history_payload.js"))
    b.if_true("Store history?", [2200, 0], "={{ $json._store === true }}")
    b.node("History", "n8n-nodes-base.executeWorkflow", 1.2, [2420, -120],
           {"source": "database", "workflowId": {"__rl": True, "value": HISTORY_ID, "mode": "id"}, "mode": "once",
            "options": {}}, onError="continueRegularOutput")
    b.code("No history", [2420, 120], code("SW_Lab_no_history.js"))
    b.code("Contract C", [2640, 0], lib + "\n" + code("SW_Lab_contract_c.js"))
    b.link("When Executed by Another Workflow", "Split tests")
    b.link("Split tests", "Any test?")
    b.link("Any test?", "Lab rules", index=0)
    b.link("Any test?", "Empty contract C", index=1)
    b.link("Lab rules", "Pick abnormal")
    b.link("Pick abnormal", "Anything to explain?")
    b.link("Anything to explain?", "Each result", index=0)
    b.link("Anything to explain?", "No explanations", index=1)
    b.link("Each result", "Collect explanations", index=0)       # loop finished: all agent answers, in order
    b.link("Each result", "Lab agent", index=1)                  # next result
    b.link("Lab agent", "Pause")
    b.link("Pause", "Each result")
    b.link("Collect explanations", "History payload")
    b.link("No explanations", "History payload")
    b.link("History payload", "Store history?")
    b.link("Store history?", "History", index=0)
    b.link("Store history?", "No history", index=1)
    b.link("History", "Contract C")
    b.link("No history", "Contract C")
    b.link("Gemini chat", "Lab agent", "ai_languageModel")
    b.link("lab_guide_search", "Lab agent", "ai_tool")
    b.link("Gemini embeddings", "lab_guide_search", "ai_embedding")
    b.link("Explanation schema", "Lab agent", "ai_outputParser")
    b.write(rel)


def point_id(rec):
    """Same id as scripts/lab/load_lab_guides.py: loading twice, by either route, never duplicates a point."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"mediexplain/lab_guides/{rec['test_name']}|{rec['section']}"))


def build_ing():
    """ING - Lab guides: one click -> the 171 MedlinePlus records embedded and upserted into Qdrant `lab_guides`.
    Explicit HTTP steps instead of the Qdrant Vector Store insert node, because that node writes random point ids
    (a second run would duplicate every point) and cannot create payload indexes. The corpus travels inside a
    generated Code node: the repository is private (no raw URL) and the n8n container may not read data/."""
    rows = [json.loads(l) for l in (ROOT / "data" / "corpus" / "lab_guides.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    records = [{"id": point_id(r), "text": r["text"], "metadata": {k: r[k] for k in ("test_name", "section", "heading", "page_title", "url")}}
               for r in rows]
    corpus_js = ("// GENERATED by scripts/lab/build_sw_lab.py from data/corpus/lab_guides.jsonl - do not edit here.\n"
                 f"const RECORDS = {json.dumps(records, ensure_ascii=False)};\n"
                 "return RECORDS.map((r) => ({ json: r }));\n")
    q = "http://qdrant:6333/collections/" + QDRANT_COLLECTION
    b = Builder("ING_Lab_guides")
    b.node("Click Execute workflow", "n8n-nodes-base.manualTrigger", 1, [0, 0], {})

    def http(name, pos, method, url, body_expr, auth=None, retry=False):
        p = {"method": method, "url": url, "sendBody": True, "specifyBody": "json", "jsonBody": body_expr,
             "options": {"timeout": 120000, "response": {"response": {"neverError": True}}}}   # a 409 "already exists" is fine
        extra = {}
        if auth:
            p.update(authentication="predefinedCredentialType", nodeCredentialType="googlePalmApi")
            extra["credentials"] = GEMINI
        if retry:      # free tier: a 429 clears within the minute
            extra.update(retryOnFail=True, maxTries=5, waitBetweenTries=30000)
            p["options"] = {"timeout": 120000}
        b.node(name, "n8n-nodes-base.httpRequest", 4.2, pos, p, **extra)

    http("Create collection", [220, 0], "PUT", q, '={{ JSON.stringify({ vectors: { size: 3072, distance: "Cosine" } }) }}')
    http("Index test_name", [440, 0], "PUT", q + "/index", '={{ JSON.stringify({ field_name: "metadata.test_name", field_schema: "keyword" }) }}')
    http("Index section", [660, 0], "PUT", q + "/index", '={{ JSON.stringify({ field_name: "metadata.section", field_schema: "keyword" }) }}')
    b.code("Corpus", [880, 0], corpus_js)
    b.node("Each batch", "n8n-nodes-base.splitInBatches", 3, [1100, 0], {"batchSize": 40, "options": {}})
    b.code("Batch request", [1320, 120], "const rows = $input.all().map((i) => i.json);\n"
           "return [{ json: { records: rows, request: { requests: rows.map((r) => ({ model: 'models/gemini-embedding-001', "
           "content: { parts: [{ text: r.text }] } })) } } }];\n")
    http("Embed (Gemini)", [1540, 120], "POST", "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:batchEmbedContents",
         "={{ JSON.stringify($json.request) }}", auth=True, retry=True)
    b.code("Build points", [1760, 120], "const recs = $('Batch request').first().json.records;\n"
           "const emb = $input.first().json.embeddings;\n"
           "if (!Array.isArray(emb) || emb.length !== recs.length) throw new Error('embedding count mismatch: ' + JSON.stringify($input.first().json).slice(0, 300));\n"
           "return [{ json: { points: recs.map((r, i) => ({ id: r.id, vector: emb[i].values, payload: { content: r.text, metadata: r.metadata } })) } }];\n")
    b.node("Upsert", "n8n-nodes-base.httpRequest", 4.2, [1980, 120], {
        "method": "PUT", "url": q + "/points?wait=true", "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ points: $json.points }) }}", "options": {"timeout": 120000}},
           retryOnFail=True, maxTries=3, waitBetweenTries=10000)
    b.node("Pause", "n8n-nodes-base.wait", 1.1, [2200, 120], {"amount": 15, "unit": "seconds"})
    http("Count points", [1320, -120], "POST", q + "/points/count", '={{ JSON.stringify({ exact: true }) }}')
    b.code("Collect", [1540, -120], "const n = $input.first().json.result ? $input.first().json.result.count : null;\n"
           "return [{ json: { collection: 'lab_guides', points: n, expected: " + str(len(records)) + ", ok: n === " + str(len(records)) + " } }];\n")
    b.link("Click Execute workflow", "Create collection")
    b.link("Create collection", "Index test_name")
    b.link("Index test_name", "Index section")
    b.link("Index section", "Corpus")
    b.link("Corpus", "Each batch")
    b.link("Each batch", "Count points", index=0)         # loop finished
    b.link("Each batch", "Batch request", index=1)        # next 40 records
    b.link("Batch request", "Embed (Gemini)")
    b.link("Embed (Gemini)", "Build points")
    b.link("Build points", "Upsert")
    b.link("Upsert", "Pause")
    b.link("Pause", "Each batch")
    b.link("Count points", "Collect")
    b.write("workflows/ING_Lab_guides.json", timeout=900)


if __name__ == "__main__":
    build_history()
    build_ing()
    build_lab("SW_Lab", "workflows/SW_Lab.json")
    build_lab("EVAL_Lab_v1", "workflows/eval/EVAL_Lab_v1.json", prompt_version="v1")
