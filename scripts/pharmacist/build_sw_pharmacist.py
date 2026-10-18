"""Build workflows/SW_Pharmacist.json from its parts (Person 3).

Code node bodies live in workflows/code/SW_Pharmacist_*.js, the agent prompt in prompts/PHARMACIST.md
(latest version's ```text block), the alias table in data/brand_to_generic.csv. Re-run after changing any.

Usage:  python scripts/pharmacist/build_sw_pharmacist.py
Then:   import workflows/SW_Pharmacist.json in n8n, pick the credentials "Gemini - <name>" and
        "Qdrant - local", publish it. Tests: node scripts/pharmacist/test_pharmacist.js
"""
import csv
import json
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "workflows" / "code"
# Free tier, measured 18 Oct: gemini-3.8-flash = 20 requests/DAY, gemini-3.5-flash = 5 requests/MINUTE
# (an agent uses ~3 per drug, so both failed with 429 on one prescription). gemini-3.5-flash-lite took a
# burst of 12 calls without a refusal.
MODEL = "models/gemini-3.5-flash-lite"
QDRANT_URL = "http://qdrant:6333"          # docker-compose service name, seen from the n8n container
# One n8n credential per Gemini key (= per Google project = per quota): "Gemini - key 1" ... "Gemini - key 3",
# created from GEMINI_API_KEY, GEMINI_API_KEY2, GEMINI_API_KEY3 of .env. Spreading the pieces over the keys keeps
# one busy piece (Reader, Pharmacist, Lab) from using up the free-tier quota of the others.
# Pharmacist (chat + embeddings) = key 2; Reader/Voice = key 1; Lab = key 3.
GEMINI = {"googlePalmApi": {"id": "geminiKey2", "name": "Gemini - key 2"}}          # chat (generateContent)
GEMINI_EMB = {"googlePalmApi": {"id": "geminiKey3", "name": "Gemini - key 3"}}      # query embeddings
# Chat and embeddings have separate daily quotas. On 18 Oct keys 1 and 2 had used up their 1,000 embeddings/day
# loading the corpus, so the embeddings for the live searches (2 per drug) come from key 3.
QDRANT = {"qdrantApi": {"id": "qdrantCredential", "name": "Qdrant - local"}}

SCHEMA = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean"},
        "purpose": {"type": "string"},
        "how_to_take": {"type": "string"},
        "common_side_effects": {"type": "array", "items": {"type": "string"}},
        "warnings": {"type": "array", "items": {"type": "string"}},
        "sources": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["found", "purpose", "how_to_take", "common_side_effects", "warnings", "sources"],
}


def prompt():
    text = (ROOT / "prompts" / "PHARMACIST.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```text\n(.*?)```", text, flags=re.S)
    return blocks[-1].strip()


def resolve_code():
    keys, aliases = [], {}
    with open(ROOT / "data" / "drug_list.csv", encoding="utf-8") as f:
        keys = [r["drug_generic"].strip() for r in csv.DictReader(f)]
    with open(ROOT / "data" / "brand_to_generic.csv", encoding="utf-8") as f:
        aliases = {r["alias"].strip().lower(): r["drug_generic"].strip() for r in csv.DictReader(f)}
    code = (CODE / "SW_Pharmacist_resolve.js").read_text(encoding="utf-8")
    return code.replace("__KEYS__", json.dumps(keys)).replace("__ALIASES__", json.dumps(aliases, sort_keys=True))


def node(name, type_, version, pos, params, **extra):
    # n8n stores node ids in varchar(36): longer ids make the publish step fail (seen 18 Oct), so use a UUID.
    return {"parameters": params, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"mediexplain/SW_Pharmacist/{name}")),
            "name": name, "type": type_, "typeVersion": version, "position": pos, **extra}


def code_node(name, file, pos, js=None):
    return node(name, "n8n-nodes-base.code", 2, pos, {"jsCode": js or (CODE / file).read_text(encoding="utf-8")})


RETRY = {"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 5000}

nodes = [
    node("When Executed by Another Workflow", "n8n-nodes-base.executeWorkflowTrigger", 1.1, [0, 0],
         {"inputSource": "passthrough"}),
    code_node("Resolve names", None, [220, 0], resolve_code()),
    node("Any drug?", "n8n-nodes-base.if", 2.2, [440, 0], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
            "conditions": [{"id": "no-drugs", "leftValue": "={{ $json.no_drugs === true }}", "rightValue": True,
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
            "combinator": "and"},
        "options": {}}),
    code_node("Empty contract B", "SW_Pharmacist_empty.js", [660, -200]),
    # One drug at a time + a pause: free tier gemini-3.5-flash-lite = 15 requests/minute and a drug needs 3.
    node("Each drug", "n8n-nodes-base.splitInBatches", 3, [660, 60], {"batchSize": 1, "options": {}}),
    node("Pause", "n8n-nodes-base.wait", 1.1, [1100, 260], {"amount": 12, "unit": "seconds"}),
    node("Pharmacist agent", "@n8n/n8n-nodes-langchain.agent", 3.1, [700, 60], {
        "promptType": "define",
        "text": "={{ JSON.stringify({ name_on_doc: $json.name_on_doc, generic: $json.generic, in_our_database: $json.in_corpus }) }}",
        "hasOutputParser": True,
        # NO "batching" option: with it the agent looped ~26 model calls per drug instead of 3 (measured
        # 18 Oct: 104 calls for RX-002, 10-min timeout). Rate limit (free tier gemini-3.5-flash-lite =
        # 15 requests/minute, ~3 per drug) is handled by retrying a 429 after 20 s instead.
        "options": {"systemMessage": prompt(), "maxIterations": 5}},
        onError="continueRegularOutput", retryOnFail=True, maxTries=3, waitBetweenTries=20000),
    node("Gemini chat", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1, [520, 300],
         # 8192: gemini-3.8-flash spends output tokens on thinking; with 2048 the JSON answer was cut
         # ("empty response to the Structured Output Parser").
         {"modelName": MODEL, "options": {"temperature": 0, "maxOutputTokens": 8192}}, credentials=GEMINI),
    node("drug_label_search", "@n8n/n8n-nodes-langchain.vectorStoreQdrant", 1.3, [700, 300], {
        "mode": "retrieve-as-tool",
        "toolDescription": "Search the official label of the medicine you are explaining (already filtered to it). "
                           "Input: a short question, e.g. 'most common side effects'. Returns label passages.",
        "qdrantCollection": {"__rl": True, "value": "drugs_sections", "mode": "id"},
        "topK": 5,
        "options": {"searchFilterJson": "={{ JSON.stringify({ must: [{ key: 'metadata.drug_generic', match: { value: $json.generic } }] }) }}"}},
        credentials=QDRANT),
    node("Gemini embeddings", "@n8n/n8n-nodes-langchain.embeddingsGoogleGemini", 1, [700, 500],
         {"modelName": "models/gemini-embedding-001"}, credentials=GEMINI_EMB),
    # HTTP Request node used as a tool. (The older toolHttpRequest node fails in n8n 2.x:
    # "has a supplyData method but no execute method".) openFDA answers 404 when nothing matches.
    node("openfda_label", "n8n-nodes-base.httpRequestTool", 4.2, [900, 300], {
        "toolDescription": "Fetch the official US FDA label of a medicine that is NOT in our database. "
                           "Use only when in_our_database is false. An error or 404 means: not found.",
        "method": "GET",
        "url": "https://api.fda.gov/drug/label.json",
        "sendQuery": True,
        "specifyQuery": "keypair",
        "queryParameters": {"parameters": [
            {"name": "search", "value": "={{ 'openfda.generic_name.exact:\"' + $fromAI('generic_upper', "
                                        "'the generic name of the medicine in UPPERCASE, e.g. GLICLAZIDE', 'string') + '\"' }}"},
            {"name": "limit", "value": "1"}]},
        "options": {}}),
    node("Contract B entry schema", "@n8n/n8n-nodes-langchain.outputParserStructured", 1.3, [1100, 300],
         {"schemaType": "manual", "inputSchema": json.dumps(SCHEMA, indent=2)}),
    code_node("Assemble drug", "SW_Pharmacist_assemble.js", [1100, 60]),
    node("Interaction text", "n8n-nodes-base.httpRequest", 4.2, [1320, 60], {
        "method": "POST",
        "url": f"{QDRANT_URL}/collections/drugs_sections/points/scroll",
        "sendBody": True,
        "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ filter: { must: [ { key: 'metadata.drug_generic', match: { value: $json.generic } }, "
                    "{ key: 'metadata.section', match: { value: 'drug_interactions' } } ] }, limit: 40, with_payload: true, with_vector: false }) }}",
        "options": {}}, **RETRY),
    code_node("Contract B", "SW_Pharmacist_contract_b.js", [1540, 60]),
]


def link(a, b, kind="main", index=0):
    conns.setdefault(a, {}).setdefault(kind, [])
    while len(conns[a][kind]) <= index:
        conns[a][kind].append([])
    conns[a][kind][index].append({"node": b, "type": kind, "index": 0})


conns = {}
link("When Executed by Another Workflow", "Resolve names")
link("Resolve names", "Any drug?")
link("Any drug?", "Empty contract B", index=0)          # true: no drug
link("Any drug?", "Each drug", index=1)                 # false: drugs to explain
link("Each drug", "Assemble drug", index=0)             # loop finished: all agent answers, in order
link("Each drug", "Pharmacist agent", index=1)          # next drug
link("Pharmacist agent", "Pause")
link("Pause", "Each drug")
link("Assemble drug", "Interaction text")
link("Interaction text", "Contract B")
link("Gemini chat", "Pharmacist agent", "ai_languageModel")
link("drug_label_search", "Pharmacist agent", "ai_tool")
link("openfda_label", "Pharmacist agent", "ai_tool")
link("Gemini embeddings", "drug_label_search", "ai_embedding")
link("Contract B entry schema", "Pharmacist agent", "ai_outputParser")

workflow = {"name": "SW_Pharmacist", "nodes": nodes, "pinData": {}, "connections": conns, "active": False,
            # 10 min: 4 drugs x (15 s pause + ~3 model calls). A stalled Google call has no timeout of its own
            # (an RX-002 test hung for 18 min), so the workflow gets one and fails cleanly instead.
            "settings": {"executionOrder": "v1", "executionTimeout": 600}, "tags": []}
out = ROOT / "workflows" / "SW_Pharmacist.json"
out.write_text(json.dumps(workflow, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print("wrote", out.relative_to(ROOT))
