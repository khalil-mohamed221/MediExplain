"""Build the four workflows that make the bot work end to end (Person 1, medo):

  workflows/SW_Pipeline.json         everything the patient can do, with no Telegram in it (so it is testable):
                                     /start /help /remember /delete, plain text, and a photo or PDF
                                     (Reader x1 or x2 -> Router -> Pharmacist | Lab -> Safety -> Writer <-> Safety -> Voice)
  workflows/MAIN_MediExplain.json    ONE Telegram update: classify it, download the file, call SW_Pipeline, send text + voice
  workflows/MAIN_Poller.json         asks Telegram for new updates every few seconds and hands each to MAIN
  workflows/ERR_Error_handler.json   any workflow that crashes: write a line in the error_log table

Why a poller and not the Telegram Trigger node: the trigger needs a public https address, and the address is an environment
variable of the n8n container (WEBHOOK_URL) - changing it means recreating the container, which this machine cannot do
(SETUP.md section 11). Polling needs nothing but internet, and works after any restart on any network. To switch to a webhook
later, put a Telegram Trigger in front of MAIN_MediExplain: its input is the same Telegram update.

Code lives in workflows/code/SW_Pipeline_*.js and MAIN_*.js (tested by scripts/main/test_main.js). The two secrets MAIN needs
inside its nodes are placeholders (__TELEGRAM_BOT_TOKEN__, __USER_HASH_SECRET__) that scripts/dev/n8n_local_setup.py fills in at
import: the files in git never contain a secret.

Usage:  python scripts/main/build_main.py     Then: python scripts/dev/n8n_local_setup.py
"""
import importlib.util
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("build_sw_lab", ROOT / "scripts" / "lab" / "build_sw_lab.py")
_lab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_lab)
Builder, code = _lab.Builder, _lab.code

IDS = {"reader": "swReader", "router": "swRouter", "pharmacist": "swPharmacist", "lab": "swLab", "history": "swHistory",
       "safety": "swSafety", "writer": "swWriter", "voice": "swVoice", "pipeline": "swPipeline", "main": "mainMediExplain",
       "error": "errHandler"}
TELEGRAM = {"telegramApi": {"id": "telegramCredential", "name": "Telegram - MediExplain"}}
POSTGRES = _lab.POSTGRES
TOKEN = "__TELEGRAM_BOT_TOKEN__"

SQL_ERROR_LOG = "INSERT INTO error_log (workflow, node, message, execution_id) VALUES ($1, $2, $3, $4)"


class Flow(Builder):
    def write(self, rel, timeout=600, **settings):
        wf = {"name": self.name, "nodes": self.nodes, "pinData": {}, "connections": self.conns, "active": False,
              "settings": {"executionOrder": "v1", "executionTimeout": timeout, **settings}, "tags": []}
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(wf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print("wrote", rel)

    def call(self, name, pos, key, mode="once", wait=True, **extra):
        opts = {} if wait else {"waitForSubWorkflow": False}
        self.node(name, "n8n-nodes-base.executeWorkflow", 1.2, pos,
                  {"source": "database", "workflowId": {"__rl": True, "value": IDS[key], "mode": "id"}, "mode": mode,
                   "options": opts}, **extra)

    def telegram(self, name, pos, operation, params, **extra):
        self.node(name, "n8n-nodes-base.telegram", 1.2, pos,
                  {"resource": "message" if operation != "get" else "file", "operation": operation, **params},
                  credentials=TELEGRAM, **extra)


def build_pipeline():
    p = Flow("SW_Pipeline")
    p.trigger()
    p.code("Request", [220, 0], code("SW_Pipeline_request.js"))
    p.if_true("File?", [440, 0], "={{ $json.kind === 'file' }}")
    p.if_true("Remember?", [440, 240], "={{ $json.kind === 'remember' }}")
    p.if_true("Delete?", [660, 240], "={{ $json.kind === 'delete' }}")
    p.code("Fixed reply", [880, 480], code("SW_Pipeline_fixed_reply.js"))
    # /remember and /delete: the only way the patient's data is stored or removed.
    p.call("Consent", [660, 120], "history", mode="once", onError="continueRegularOutput")
    p.code("Consent request", [560, 120], "const j = $input.first().json;\n"
           "return [{ json: { mode: 'consent', user_hash: j.user_hash } }];")
    p.code("Consent reply", [880, 120], code("SW_Pipeline_consent_reply.js"))
    p.code("Delete request", [880, 240], "const j = $input.first().json;\n"
           "return [{ json: { mode: 'delete', user_hash: j.user_hash } }];")
    p.call("Delete", [1100, 240], "history", mode="once", onError="continueRegularOutput")
    p.code("Delete reply", [1320, 240], code("SW_Pipeline_delete_reply.js"))

    # ---- a document ----
    # Reader: one read; if it fails, one more try (a 429 or a broken JSON often clears at once).
    p.call("Reader", [660, -200], "reader", onError="continueRegularOutput")
    p.if_true("First read ok?", [880, -200], "={{ !$json.error }}")
    p.code("Same file again (retry)", [1100, -80], "return [{ json: $('Request').first().json, binary: $('Request').first().binary }];")
    p.call("Reader retry", [1320, -80], "reader", onError="continueRegularOutput")
    p.if_true("Lab report?", [1540, -200], "={{ !$json.error && $json.doc_type_guess === 'lab_report' }}")
    p.code("Same file again (second read)", [1760, -320], "return [{ json: $('Request').first().json, binary: $('Request').first().binary }];")
    p.call("Reader (second read)", [1980, -320], "reader", onError="continueRegularOutput")
    p.if_true("Second read ok?", [2200, -320], "={{ !$json.error }}")
    p.code("Same file again (second retry)", [2420, -200], "return [{ json: $('Request').first().json, binary: $('Request').first().binary }];")
    p.call("Reader (second retry)", [2640, -200], "reader", onError="continueRegularOutput")
    p.code("Attach second read", [2860, -320], code("SW_Pipeline_attach_second.js"))
    p.code("Reading", [2420, -200], code("SW_Pipeline_reading.js"))
    p.call("Router", [2640, -200], "router")
    p.code("Route and reading", [2860, -200], code("SW_Pipeline_merge_reading.js"))
    p.if_true("Prescription?", [3080, -200], "={{ $json.route === 'prescription' }}")
    p.if_true("Lab route?", [3080, 40], "={{ $json.route === 'lab_report' }}")
    p.code("Not processed reply", [3300, 240], code("SW_Pipeline_not_processed.js"))
    p.code("Pharmacist input", [3300, -320], code("SW_Pipeline_pharmacist_input.js"))
    p.call("Pharmacist", [3520, -320], "pharmacist", onError="continueRegularOutput")
    p.code("Lab input", [3300, -40], code("SW_Pipeline_lab_input.js"))
    p.call("Lab", [3520, -40], "lab", onError="continueRegularOutput")
    p.code("Safety pre input", [3740, -180], code("SW_Pipeline_pre_input.js"))
    p.call("Safety pre", [3960, -180], "safety", onError="continueRegularOutput")
    p.if_true("Facts ok?", [4180, -180], "={{ !$json.error }}")
    p.code("Could not prepare", [4400, 120], code("SW_Pipeline_prepare_failed.js"))
    # Safety <-> Writer loop (max 2 rewrites, then code_only), written out as nodes with one back-edge.
    p.code("Writer start", [4400, -180], code("SW_Pipeline_writer_init.js"))
    p.code("Prepare writer", [4620, -180], code("SW_Pipeline_prepare_writer.js"))
    p.call("Writer", [4840, -180], "writer", onError="continueRegularOutput")
    p.code("After writer", [5060, -180], code("SW_Pipeline_after_writer.js"))
    p.if_true("Check?", [5280, -180], "={{ $json.action === 'check' }}")
    p.call("Safety final", [5500, -300], "safety", onError="continueRegularOutput")
    p.code("Decide", [5720, -300], code("SW_Pipeline_decide.js"))
    p.if_true("Verdict done?", [5940, -300], "={{ $json.action === 'done' }}")
    p.if_true("Writer done?", [5500, 0], "={{ $json.action === 'done' }}")
    p.if_true("Retry?", [5720, 120], "={{ $json.action === 'retry' }}")
    p.code("Final message", [6160, -200], code("SW_Pipeline_final_message.js"))
    p.call("Voice", [6380, -200], "voice", onError="continueRegularOutput")
    p.code("Reply with voice", [6600, -200], code("SW_Pipeline_reply_voice.js"))

    L = p.link
    L("When Executed by Another Workflow", "Request")
    L("Request", "File?")
    L("File?", "Reader", index=0)
    L("File?", "Remember?", index=1)
    L("Remember?", "Consent request", index=0)
    L("Remember?", "Delete?", index=1)
    L("Consent request", "Consent")
    L("Consent", "Consent reply")
    L("Delete?", "Delete request", index=0)
    L("Delete?", "Fixed reply", index=1)
    L("Delete request", "Delete")
    L("Delete", "Delete reply")
    L("Reader", "First read ok?")
    L("First read ok?", "Lab report?", index=0)
    L("First read ok?", "Same file again (retry)", index=1)
    L("Same file again (retry)", "Reader retry")
    L("Reader retry", "Lab report?")
    L("Lab report?", "Same file again (second read)", index=0)
    L("Lab report?", "Reading", index=1)
    L("Same file again (second read)", "Reader (second read)")
    L("Reader (second read)", "Second read ok?")
    L("Second read ok?", "Attach second read", index=0)
    L("Second read ok?", "Same file again (second retry)", index=1)
    L("Same file again (second retry)", "Reader (second retry)")
    L("Reader (second retry)", "Attach second read")
    L("Attach second read", "Reading")
    L("Reading", "Router")
    L("Router", "Route and reading")
    L("Route and reading", "Prescription?")
    L("Prescription?", "Pharmacist input", index=0)
    L("Prescription?", "Lab route?", index=1)
    L("Lab route?", "Lab input", index=0)
    L("Lab route?", "Not processed reply", index=1)
    L("Pharmacist input", "Pharmacist")
    L("Pharmacist", "Safety pre input")
    L("Lab input", "Lab")
    L("Lab", "Safety pre input")
    L("Safety pre input", "Safety pre")
    L("Safety pre", "Facts ok?")
    L("Facts ok?", "Writer start", index=0)
    L("Facts ok?", "Could not prepare", index=1)
    L("Writer start", "Prepare writer")
    L("Prepare writer", "Writer")
    L("Writer", "After writer")
    L("After writer", "Check?")
    L("Check?", "Safety final", index=0)
    L("Check?", "Writer done?", index=1)
    L("Safety final", "Decide")
    L("Decide", "Verdict done?")
    L("Verdict done?", "Final message", index=0)
    L("Verdict done?", "Prepare writer", index=1)           # back-edge: rewrite
    L("Writer done?", "Final message", index=0)
    L("Writer done?", "Retry?", index=1)
    L("Retry?", "Prepare writer", index=0)                  # back-edge: code_only
    L("Retry?", "Could not prepare", index=1)
    L("Final message", "Voice")
    L("Voice", "Reply with voice")
    # "Fixed reply" serves text, /start, /help, a wrong file; the other branches end in their own reply node.
    p.write("workflows/SW_Pipeline.json", timeout=1200)


def build_main():
    m = Flow("MAIN - MediExplain")
    m.trigger()
    m.code("Prepare", [220, 0], code("MAIN_prepare.js"))
    m.if_true("Ignore?", [440, 0], "={{ $json.kind === 'ignore' }}")
    m.node("Nothing to do", "n8n-nodes-base.noOp", 1, [660, -160], {})
    m.if_true("Has file?", [660, 60], "={{ $json.kind === 'file' }}")
    chat = "={{ $('Prepare').first().json.chat_id }}"
    m.telegram("Reading it now", [880, -60], "sendMessage", {
        "chatId": chat, "text": "Got it. I am reading your document now. This takes about a minute.",
        "additionalFields": {"appendAttribution": False}}, onError="continueRegularOutput")
    m.telegram("Download file", [1100, -60], "get", {
        "fileId": "={{ $('Prepare').first().json.file_id }}", "download": True,
        "additionalFields": {"mimeType": "={{ $('Prepare').first().json.mime_type }}"}},
        onError="continueRegularOutput", retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    m.code("Attach request", [1320, -60], "const req = $('Prepare').first().json;\n"
           "const item = $input.first();\n"
           "// A failed download has no binary: SW_Pipeline then answers \"could not download\".\n"
           "return [{ json: req, binary: item.binary || {} }];")
    m.call("Pipeline", [1540, 60], "pipeline", onError="continueErrorOutput")
    m.telegram("Send text", [1760, 60], "sendMessage", {
        "chatId": chat, "text": "={{ $json.reply_html }}",
        "additionalFields": {"parse_mode": "HTML", "appendAttribution": False, "disable_web_page_preview": True}},
        retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    # Telegram's answer to "Send text" replaces the item, so the voice note is taken from the Pipeline node again.
    # No audio (the voice step failed) = no item = nothing more to do: the text has already been sent.
    m.code("Voice note", [1980, 60], "const a = $('Pipeline').first().binary;\n"
           "return a && a.audio ? [{ json: {}, binary: { audio: a.audio } }] : [];")
    m.telegram("Send voice", [2200, 0], "sendAudio", {
        "chatId": chat, "binaryData": True, "binaryPropertyName": "audio",
        "additionalFields": {"fileName": "explanation.wav", "caption": "Voice version"}},
        onError="continueRegularOutput", retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    m.node("Log error", "n8n-nodes-base.postgres", 2.6, [1760, 300],
           {"resource": "database", "operation": "executeQuery", "query": SQL_ERROR_LOG,
            "options": {"queryReplacement": "={{ [ 'MAIN - MediExplain', 'Pipeline', String($json.error && $json.error.message || $json.error || 'unknown error').slice(0, 300), String($execution.id) ] }}"}},
           credentials=POSTGRES, onError="continueRegularOutput")
    m.telegram("Apology", [1980, 300], "sendMessage", {
        "chatId": chat, "text": "Sorry, something went wrong on my side and I could not finish. Nothing was saved. "
                                "Please try again in a few minutes.",
        "additionalFields": {"appendAttribution": False}}, onError="continueRegularOutput")
    L = m.link
    L("When Executed by Another Workflow", "Prepare")
    L("Prepare", "Ignore?")
    L("Ignore?", "Nothing to do", index=0)
    L("Ignore?", "Has file?", index=1)
    L("Has file?", "Reading it now", index=0)
    L("Has file?", "Pipeline", index=1)
    L("Reading it now", "Download file")
    L("Download file", "Attach request")
    L("Attach request", "Pipeline")
    L("Pipeline", "Send text", index=0)
    L("Pipeline", "Log error", index=1)
    L("Log error", "Apology")
    L("Send text", "Voice note")
    L("Voice note", "Send voice")
    m.write("workflows/MAIN_MediExplain.json", timeout=1500, errorWorkflow=IDS["error"])


def build_poller():
    q = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
    b = Flow("MAIN - Poller")
    b.node("Every 20 seconds", "n8n-nodes-base.scheduleTrigger", 1.2, [0, 0],
           {"rule": {"interval": [{"field": "seconds", "secondsInterval": 20}]}})
    # The same poll, started by hand (the "Execute workflow" button, or the n8n CLI) - used to test without waiting.
    b.node("Run once by hand", "n8n-nodes-base.manualTrigger", 1, [0, 160], {})
    b.node("Get updates", "n8n-nodes-base.httpRequest", 4.2, [220, 0],
           {"method": "GET", "url": q, "sendQuery": True,
            "queryParameters": {"parameters": [{"name": "timeout", "value": "20"}, {"name": "limit", "value": "20"},
                                               {"name": "allowed_updates", "value": "[\"message\"]"}]},
            "options": {"timeout": 35000}}, retryOnFail=True, maxTries=2, waitBetweenTries=2000,
           onError="continueRegularOutput")     # Telegram or the network down: skip this poll, try again in 5 s (no error spam)
    b.code("Offset", [440, 0], "// Telegram keeps an update until a later getUpdates asks for an offset beyond it: confirm the\n"
           "// ones we hold BEFORE handling them, so a slow document is never processed twice.\n"
           "const r = ($input.first().json || {}).result;\n"
           "if (!Array.isArray(r) || !r.length) return [];\n"
           "const last = Math.max(...r.map((u) => u.update_id));\n"
           "return [{ json: { offset: last + 1 } }];")
    b.node("Confirm updates", "n8n-nodes-base.httpRequest", 4.2, [660, 0],
           {"method": "GET", "url": q, "sendQuery": True,
            "queryParameters": {"parameters": [{"name": "offset", "value": "={{ $json.offset }}"}, {"name": "limit", "value": "1"},
                                               {"name": "timeout", "value": "0"}]},
            "options": {"timeout": 15000}}, retryOnFail=True, maxTries=2, waitBetweenTries=2000)
    b.code("Updates", [880, 0], "// One item per update. Telegram's answer to the confirming call is not used.\n"
           "return $('Get updates').first().json.result.map((u) => ({ json: u }));")
    # Not waiting for MAIN: documents are handled in parallel, and this short run ends at once.
    b.call("MAIN", [1100, 0], "main", mode="each", wait=False)
    b.link("Every 20 seconds", "Get updates")
    b.link("Run once by hand", "Get updates")
    b.link("Get updates", "Offset")
    b.link("Offset", "Confirm updates")
    b.link("Confirm updates", "Updates")
    b.link("Updates", "MAIN")
    # Long polling: Telegram holds the request open up to 20 s and answers the moment a message arrives, so replies start at once
    # and there are only 3 poll executions a minute. (saveDataSuccessExecution "none" left the rows "running" in n8n 2.43.7: not used.)
    b.write("workflows/MAIN_Poller.json", timeout=90, saveManualExecutions=True,
            errorWorkflow=IDS["error"])


def build_error_handler():
    e = Flow("ERR - Error handler")
    e.node("Error Trigger", "n8n-nodes-base.errorTrigger", 1, [0, 0], {})
    e.code("Format error", [220, 0], "// A crash anywhere: keep a short, patient-free line. n8n's error text can quote parts of the data, so it is cut.\n"
           "const j = $input.first().json || {};\n"
           "const ex = j.execution || {};\n"
           "const clip = (s, n) => String(s === undefined || s === null ? '' : s).replace(/[\\u0000-\\u001f]/g, ' ').slice(0, n);\n"
           "return [{ json: { workflow: clip((j.workflow || {}).name, 80), node: clip(ex.lastNodeExecuted, 80),\n"
           "  message: clip((ex.error || {}).message || 'unknown error', 300), execution_id: clip(ex.id, 40) } }];")
    e.node("Write error_log", "n8n-nodes-base.postgres", 2.6, [440, 0],
           {"resource": "database", "operation": "executeQuery", "query": SQL_ERROR_LOG,
            "options": {"queryReplacement": "={{ [ $json.workflow, $json.node, $json.message, $json.execution_id ] }}"}},
           credentials=POSTGRES)
    e.link("Error Trigger", "Format error")
    e.link("Format error", "Write error_log")
    e.write("workflows/ERR_Error_handler.json", timeout=60)


if __name__ == "__main__":
    build_pipeline()
    build_main()
    build_poller()
    build_error_handler()
