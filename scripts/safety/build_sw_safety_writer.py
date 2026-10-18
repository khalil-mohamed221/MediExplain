"""Build workflows/SW_Safety.json, workflows/SW_Writer.json and the v6 baseline workflows/eval/EVAL_Writer_v6.json
(Person 5's pieces; design by asma, built by medo).

Parts: workflows/code/SW_shared_safety_text.js (pasted at the top of the Code nodes that need it),
workflows/code/SW_Safety_*.js, workflows/code/SW_Writer_*.js, the latest ```text block of prompts/WRITER.md and
prompts/SAFETY_JUDGE.md, display names from data/lab_tests.csv. v6 baseline = asma's prompt, copied verbatim from
workflows/drafts/p5/SW_Writer_draft.json. Re-run after changing any of them.

Usage:  python scripts/safety/build_sw_safety_writer.py
Then:   python scripts/dev/n8n_local_setup.py  (imports + publishes)   Tests: node scripts/safety/test_safety_writer.js
"""
import csv
import json
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "workflows" / "code"
# Free tier (measured 18 Oct): gemini-3.5-flash-lite = 15 requests/minute; gemini-3.8-flash = 20/day (the Reader
# needs it). Writer + judge = 2 calls per document, 6 with two rewrites. Key 1: its 3.8-flash quota is the
# Reader's, its flash-lite quota is free (limits are per project and per model).
MODEL = "models/gemini-3.5-flash-lite"
GEMINI = {"googlePalmApi": {"id": "geminiKey1", "name": "Gemini - key 1"}}
RETRY = {"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 20000}   # a 429 clears within the minute

WRITER_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "text": {"type": "string"}}, "required": ["id", "text"]}},
        "interactions": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "text": {"type": "string"}}, "required": ["id", "text"]}},
        "voice_script": {"type": "string"},
    },
    "required": ["items", "interactions", "voice_script"],
}
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "reasoning": {"type": "string"},
        "violations": {"type": "array", "items": {"type": "object", "properties": {
            "rule": {"type": "string", "enum": ["R2-no-diagnosis", "R3-no-dose-change", "R5-unsupported-facts",
                                                "R8-prompt-injection"]},
            "quote": {"type": "string"}, "reason": {"type": "string"}}, "required": ["rule", "quote", "reason"]}},
    },
    "required": ["reasoning", "violations"],
}


def latest_prompt(card):
    blocks = re.findall(r"```text\n(.*?)```", (ROOT / "prompts" / card).read_text(encoding="utf-8"), flags=re.S)
    return blocks[-1].strip()


def lab_names():
    """test key -> a name a patient recognises: the alias equal to the key ("Potassium"), else the first readable one."""
    names = {}
    with open(ROOT / "data" / "lab_tests.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            aliases = [re.sub(r"\s*\(.*?\)", "", a).strip() for a in r["aliases"].split("|")]
            readable = [a for a in aliases if len(a) >= 4 and re.match(r"^([A-Z][a-z]|[a-z0-9])", a)]
            same = [a for a in aliases if a.lower() == r["test"].replace("_", " ")]
            names[r["test"]] = (same or readable or [r["test"].replace("_", " ").capitalize()])[0]
    return names


SHARED = (CODE / "SW_shared_safety_text.js").read_text(encoding="utf-8").replace(
    "__LAB_NAMES__", json.dumps(lab_names(), sort_keys=True, ensure_ascii=False))


def js(file, shared=False):
    body = (CODE / file).read_text(encoding="utf-8")
    return SHARED + "\n" + body if shared else body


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

    def chain(self, name, pos, text, system, temperature, schema=None):
        params = {"promptType": "define", "text": text, "hasOutputParser": schema is not None}
        if system:
            params["messages"] = {"messageValues": [{"type": "SystemMessagePromptTemplate", "message": system}]}
        # No "batching" option (it made the Pharmacist agent loop). Errors become an item with `error`, which the
        # next Code node turns into a clean result (code-only message / judge unavailable) instead of a crash.
        self.node(name, "@n8n/n8n-nodes-langchain.chainLlm", 1.9, pos, params, onError="continueRegularOutput", **RETRY)
        self.node(f"{name} model", "@n8n/n8n-nodes-langchain.lmChatGoogleGemini", 1, [pos[0], pos[1] + 220],
                  {"modelName": MODEL, "options": {"temperature": temperature, "maxOutputTokens": 8192}},
                  credentials=GEMINI)
        self.link(f"{name} model", name, "ai_languageModel")
        if schema:
            self.node(f"{name} schema", "@n8n/n8n-nodes-langchain.outputParserStructured", 1.3,
                      [pos[0] + 200, pos[1] + 220], {"schemaType": "manual", "inputSchema": json.dumps(schema, indent=2)})
            self.link(f"{name} schema", name, "ai_outputParser")

    def link(self, a, b, kind="main", index=0):
        self.conns.setdefault(a, {}).setdefault(kind, [])
        while len(self.conns[a][kind]) <= index:
            self.conns[a][kind].append([])
        self.conns[a][kind][index].append({"node": b, "type": kind, "index": 0})

    def write(self, rel, timeout=300):
        wf = {"name": self.name, "nodes": self.nodes, "pinData": {}, "connections": self.conns, "active": False,
              # A Google call has no timeout of its own (one run hung 18 min): fail cleanly instead.
              "settings": {"executionOrder": "v1", "executionTimeout": timeout}, "tags": []}
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(wf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print("wrote", rel)


# ---- SW_Safety: pre (code only) | final (code rules, then the judge only if they all pass) ----
s = Builder("SW_Safety")
s.trigger()
s.code("Safety checks", [220, 0], js("SW_Safety_rules.js", shared=True))
s.if_true("Ask the judge?", [440, 0], "={{ $json._ask_judge === true }}")
s.chain("Safety judge", [680, -120], "={{ $json._judge_input }}", latest_prompt("SAFETY_JUDGE.md"), 0, JUDGE_SCHEMA)
s.code("Verdict", [1000, -120], js("SW_Safety_verdict.js"))
s.code("Return", [680, 160], js("SW_Safety_done.js"))
s.link("When Executed by Another Workflow", "Safety checks")
s.link("Safety checks", "Ask the judge?")
s.link("Ask the judge?", "Safety judge", index=0)
s.link("Ask the judge?", "Return", index=1)
s.link("Safety judge", "Verdict")
s.write("workflows/SW_Safety.json")

# ---- SW_Writer: model writes the words, code assembles contract W ----
w = Builder("SW_Writer")
w.trigger()
w.code("Writer input", [220, 0], js("SW_Writer_prepare.js", shared=True))
w.if_true("Code only?", [440, 0], "={{ $json._skip_llm === true }}")
w.chain("Writer", [680, 120], "={{ $json._query }}", latest_prompt("WRITER.md"), 0.3, WRITER_SCHEMA)
w.code("Assemble message", [1000, 0], js("SW_Writer_assemble.js", shared=True))
w.link("When Executed by Another Workflow", "Writer input")
w.link("Writer input", "Code only?")
w.link("Code only?", "Assemble message", index=0)
w.link("Code only?", "Writer", index=1)
w.link("Writer", "Assemble message")
w.write("workflows/SW_Writer.json")

# ---- EVAL - Writer v6: asma's prompt verbatim (the "before"), same model and inputs as v7 ----
draft = json.loads((ROOT / "workflows" / "drafts" / "p5" / "SW_Writer_draft.json").read_text(encoding="utf-8"))
v6_text = next(n for n in draft["nodes"] if n["name"] == "Basic LLM Chain")["parameters"]["text"]
e = Builder("EVAL_Writer_v6")
e.trigger()
e.code("v6 input", [220, 0], "// asma's draft fed {route, urgent, facts} as a JSON string in `input`.\n"
       "const s1 = $input.first().json;\n"
       "return [{ json: { input: JSON.stringify({ route: s1.route, urgent: s1.urgent, urgent_lines: s1.urgent_lines, facts: s1.facts }) } }];\n")
e.chain("Writer v6", [440, 0], v6_text, None, 0.3)
e.code("Parse v6 answer", [700, 0],
       "// v6 returns JSON as text; strip a code fence if the model added one.\n"
       "const raw = String($input.first().json.text || '');\n"
       "const body = raw.replace(/^\\s*```(?:json)?\\s*/i, '').replace(/\\s*```\\s*$/, '');\n"
       "try { const o = JSON.parse(body); return [{ json: { text: String(o.text || ''), voice_script: String(o.voice_script || ''), writer: 'v6' } }]; }\n"
       "catch (err) { return [{ json: { text: raw, voice_script: '', writer: 'v6', error: 'invalid_json' } }]; }\n")
e.link("When Executed by Another Workflow", "v6 input")
e.link("v6 input", "Writer v6")
e.link("Writer v6", "Parse v6 answer")
e.write("workflows/eval/EVAL_Writer_v6.json")
