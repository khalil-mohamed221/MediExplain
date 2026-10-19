#!/usr/bin/env python3
"""Reset the LOCAL n8n test instance and load the current workflows (medo, Person 1).

What it does (docker container names from docker-compose, project "mediexplain"):
  1. deletes every workflow in the local n8n database (a dev database - never run this on a shared server);
  2. (re)creates the credentials from .env:  "Gemini - key 1..3" (GEMINI_API_KEY, GEMINI_API_KEY2, ...) and
     "Qdrant - local". Keys go through a temporary file inside the container that is removed right after;
  3. imports SW_Router, SW_Pharmacist, SW_Safety, SW_Writer (+ EVAL_Writer_v6, the old Writer prompt) from
     workflows/ and PUBLISHES them (n8n 2.x only calls published sub-workflows), plus clearly named test workflows
     you can run by hand in the n8n screen:
        TEST - Router (5 cases) / TEST - Pharmacist RX-001 / TEST - Pharmacist RX-002 /
        TEST - Safety + Writer (LAB-001, RX-002) / EVAL - Safety + Writer v7, v6 / EVAL - Final check /
        TEST - History / TEST - Lab with history / EVAL - Lab explanations (v1, current)
     and ING_Lab_guides (manual: embeds the lab guides into Qdrant).
     The bot itself: SW_Reader, SW_Voice, SW_Pipeline, MAIN - MediExplain, ERR - Error handler (published) and
     MAIN - Poller (imported INACTIVE: it answers real Telegram messages as soon as it is active, so you switch it on
     yourself). Two secrets are written into the imported copies only (never into git): the bot token and the hash secret.
     Credentials also made from .env: "Telegram - MediExplain" and "Gemini TTS - key 1" (header auth for SW_Voice).
  4. restarts n8n.

Usage:   python scripts/dev/n8n_local_setup.py                      everything (about 10 minutes)
         python scripts/dev/n8n_local_setup.py --tests                       only the TEST - / EVAL - workflows (about 1 minute)
         python scripts/dev/n8n_local_setup.py --only SW_Reader SW_Voice     only these workflow files (name without .json):
                                                       replaces and republishes them, nothing else is touched (about 1 minute)
Needs:   docker compose stack running (docker compose up -d), .env filled in.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _container(service):
    """Container id of a docker-compose service (works whatever the project folder is called)."""
    r = subprocess.run(["docker", "compose", "ps", "-q", service], cwd=ROOT, capture_output=True, text=True)
    cid = r.stdout.strip().splitlines()[0] if r.stdout.strip() else ""
    if not cid:
        sys.exit(f"service '{service}' is not running: start the stack first with  docker compose up -d")
    return cid


N8N, PG = _container("n8n"), _container("postgres")
SUBS = {  # file -> fixed id
    "workflows/SW_Router.json": "swRouter",
    "workflows/SW_Pharmacist.json": "swPharmacist",
    "workflows/SW_Safety.json": "swSafety",
    "workflows/SW_Writer.json": "swWriter",
    "workflows/eval/EVAL_Writer_v6.json": "evalWriterV6",     # asma's Writer prompt v6, the "before"
    "workflows/SW_History.json": "swHistory",
    "workflows/SW_Lab.json": "swLab",
    "workflows/eval/EVAL_Lab_v1.json": "evalLabV1",           # asma's Lab prompt v1, the "before"
    "workflows/SW_Reader.json": "swReader",                   # P2: file -> contract A (takes the file MAIN attached)
    "workflows/SW_Voice.json": "swVoice",                     # P2: voice_script -> audio
    "workflows/SW_Pipeline.json": "swPipeline",               # everything the patient can do, without Telegram
    "workflows/MAIN_MediExplain.json": "mainMediExplain",     # one Telegram update
    "workflows/ERR_Error_handler.json": "errHandler",
}
# Run by hand with the "Execute workflow" button (manual trigger): imported, not published.
MANUAL = {
    "workflows/ING_Lab_guides.json": "ingLabGuides",          # embeds the 171 MedlinePlus records into Qdrant lab_guides
    "workflows/MAIN_Poller.json": "mainPoller",               # the live bot: switch it on in the n8n screen (Active)
    "workflows/eval/EVAL_Retrieval.json": "evalRetrieval",    # P6: retrieval evaluation, one click (python eval/retrieval/run_retrieval.py)
}


def run(*cmd, check=True, input=None, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", input=input,
                       env={**__import__("os").environ, "MSYS_NO_PATHCONV": "1"}, **kw)
    if check and r.returncode:
        sys.exit(f"command failed: {' '.join(cmd[:4])}...\n{(r.stdout + r.stderr)[-600:]}")
    return r.stdout


def restart_n8n():
    """Restart n8n and wait until its JavaScript task runner has registered. A workflow started before that fails in its first
    Code node with "Task request timed out" (seen 19 Oct: three test groups ended as "could not read your document" for that reason)."""
    import time
    run("docker", "restart", N8N)
    for _ in range(45):
        time.sleep(2)
        logs = subprocess.run(["docker", "logs", "--since", "3m", N8N], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if "Registered runner" in logs.stdout + logs.stderr:
            break
    time.sleep(3)


def env_values():
    out = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Z0-9_]+)=(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def container_env(container, name):
    """Value of an environment variable INSIDE a running container (never printed)."""
    r = subprocess.run(["docker", "exec", container, "printenv", name], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout.rstrip("\n") if r.returncode == 0 else None


def docker_cp(local, remote):
    run("docker", "cp", str(local), f"{N8N}:{remote}")


def n8n(*args, broker_port=None):
    cmd = ["docker", "exec"] + (["-e", f"N8N_RUNNERS_BROKER_PORT={broker_port}"] if broker_port else []) + [N8N, "n8n", *args]
    return run(*cmd, check=False)


def caller(wf_id, name, sub_id, inputs):
    code = "return " + json.dumps([{"json": i} for i in inputs], ensure_ascii=False) + ";"
    return {
        "id": wf_id, "name": name, "active": False, "settings": {"executionOrder": "v1"},
        "nodes": [
            {"parameters": {}, "id": "00000000-0000-4000-8000-000000000001", "name": "Click Execute workflow",
             "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0, 0]},
            {"parameters": {"jsCode": code}, "id": "00000000-0000-4000-8000-000000000002", "name": "Inputs",
             "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [220, 0]},
            {"parameters": {"source": "database", "workflowId": {"__rl": True, "value": sub_id, "mode": "id"},
                            "mode": "each", "options": {}},
             "id": "00000000-0000-4000-8000-000000000003", "name": "Call the workflow",
             "type": "n8n-nodes-base.executeWorkflow", "typeVersion": 1.2, "position": [440, 0]},
        ],
        "connections": {"Click Execute workflow": {"main": [[{"node": "Inputs", "type": "main", "index": 0}]]},
                        "Inputs": {"main": [[{"node": "Call the workflow", "type": "main", "index": 0}]]}},
    }


def chain(wf_id, name, inputs, steps):
    """Manual trigger -> Inputs -> steps, run one after the other. A step is ("call", label, sub_id) or
    ("code", label, js). Each "call" runs the sub-workflow once per item, in order."""
    nodes = [{"parameters": {}, "id": "00000000-0000-4000-8000-000000000001", "name": "Click Execute workflow",
              "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0, 0]},
             {"parameters": {"jsCode": "return " + json.dumps([{"json": i} for i in inputs], ensure_ascii=False) + ";"},
              "id": "00000000-0000-4000-8000-000000000002", "name": "Inputs", "type": "n8n-nodes-base.code",
              "typeVersion": 2, "position": [220, 0]}]
    for k, (kind, label, arg) in enumerate(steps, 3):
        if kind == "call":
            params, type_, version = ({"source": "database", "workflowId": {"__rl": True, "value": arg, "mode": "id"},
                                       "mode": "each", "options": {}}, "n8n-nodes-base.executeWorkflow", 1.2)
        else:
            params, type_, version = {"jsCode": arg}, "n8n-nodes-base.code", 2
        nodes.append({"parameters": params, "id": f"00000000-0000-4000-8000-{k:012d}", "name": label, "type": type_,
                      "typeVersion": version, "position": [220 * (k - 1), 0]})
    conns = {a["name"]: {"main": [[{"node": b["name"], "type": "main", "index": 0}]]} for a, b in zip(nodes, nodes[1:])}
    return {"id": wf_id, "name": name, "active": False, "settings": {"executionOrder": "v1"}, "nodes": nodes,
            "connections": conns}


TO_FINAL = ("return $input.all().map((w, i) => ({ json: { mode: 'final', text: w.json.text, "
            "voice_script: w.json.voice_script, facts: $('Safety pre').all()[i].json } }));")
COLLECT = ("const ins = $('Inputs').all(), s1 = $('Safety pre').all(), w = $('Writer').all();\n"
           "return $input.all().map((f, i) => ({ json: { id: ins[i].json.id, s1: s1[i].json, writer: w[i].json, final: f.json } }));")


def pipeline(wf_id, name, cases, writer_id):
    """Contract B/C -> SW_Safety pre -> a Writer -> SW_Safety final, for each case (the real pipeline segment)."""
    inputs = [{"id": c["id"], "mode": "pre", "route": c["route"], "facts": c["facts"]} for c in cases]
    return chain(wf_id, name, inputs, [("call", "Safety pre", "swSafety"), ("call", "Writer", writer_id),
                                       ("code", "To final check", TO_FINAL), ("call", "Safety final", "swSafety"),
                                       ("code", "Collect", COLLECT)])


def history_tests():
    """Pure database test of SW_History (no model, no quota): consent -> two documents -> no-consent user -> /delete."""
    def t(test, value, unit, std, unit_std, lo, hi, status):
        return {"test": test, "value": value, "unit": unit, "ref_low": lo, "ref_high": hi, "status": status,
                "value_std": std, "unit_std": unit_std}
    a, b = "testhashAAAA01", "testhashBBBB02"
    items = [
        {"id": "H1-consent", "mode": "consent", "user_hash": a},
        {"id": "H2-first-report", "mode": "record", "user_hash": a, "doc_date": "2026-08-12",
         "tests": [t("potassium", 4.6, "mmol/L", 4.6, "mmol/L", 3.5, 5.1, "normal"),
                   t("glucose", 5.0, "mmol/L", 90.09, "mg/dL", 3.9, 5.6, "normal")]},
        {"id": "H3-second-report", "mode": "record", "user_hash": a, "doc_date": "2026-10-18",
         "tests": [t("potassium", 6.8, "mmol/L", 6.8, "mmol/L", 3.5, 5.1, "critical_high"),
                   t("glucose", 126, "mg/dL", 126, "mg/dL", 70, 99, "high"),
                   t("alt", 58, "U/L", 58, "U/L", 7, 56, "high")]},
        {"id": "H4-no-consent", "mode": "record", "user_hash": b, "doc_date": "2026-10-18",
         "tests": [t("potassium", 5.0, "mmol/L", 5.0, "mmol/L", 3.5, 5.1, "normal")]},
        {"id": "H5-delete", "mode": "delete", "user_hash": a},
        {"id": "H6-after-delete", "mode": "record", "user_hash": a, "doc_date": "2026-10-19",
         "tests": [t("potassium", 4.9, "mmol/L", 4.9, "mmol/L", 3.5, 5.1, "normal")]},
        {"id": "H7-delete-nobody", "mode": "delete", "user_hash": b},
        {"id": "H8-bad-mode", "mode": "wipe", "user_hash": a},
        {"id": "H9-bad-hash", "mode": "record", "user_hash": "x", "tests": []},
        {"id": "H10-injection-in-fields", "mode": "consent", "user_hash": "x'; DROP TABLE users;--"},
    ]
    collect = ("const ins = $('Inputs').all();\nreturn $input.all().map((r, i) => "
               "({ json: { id: ins[i].json.id, result: r.json } }));")
    return chain("testHistory", "TEST - History (consent, 2 reports, /delete)", items,
                 [("call", "History", "swHistory"), ("code", "Collect", collect)])


def lab_history_test():
    """SW_Lab + SW_History together: consent -> older report -> today's report (trend across units) -> /delete ->
    report after the delete (no trend). Uses the model for the abnormal results of report 2 (about 6)."""
    gt = json.loads((ROOT / "test_set" / "ground_truth" / "LAB-001.json").read_text(encoding="utf-8"))
    user = "testhashLAB003"
    old = {"user_hash": user, "doc_date": "2026-08-12", "tests": [
        {"name": "K", "value": 4.6, "unit": "mmol/L", "ref_low": 3.5, "ref_high": 5.1, "printed_flag": None, "confidence": 1.0},
        {"name": "Glucose", "value": 5.0, "unit": "mmol/L", "ref_low": 3.9, "ref_high": 5.6, "printed_flag": None, "confidence": 1.0}]}
    today = {"user_hash": user, "doc_date": "2026-10-18", "tests": gt["tests"]}
    after = {"user_hash": user, "doc_date": "2026-10-19", "tests": [gt["tests"][1]]}
    arg = lambda x: "return [{ json: " + json.dumps(x, ensure_ascii=False) + " }];"
    inputs = [{"id": "start"}]
    steps = [("code", "Consent request", arg({"mode": "consent", "user_hash": user})), ("call", "Consent", "swHistory"),
             ("code", "Report 1", arg(old)), ("call", "Lab 1 (12 Aug)", "swLab"),
             ("code", "Report 2", arg(today)), ("call", "Lab 2 (18 Oct)", "swLab"),
             ("code", "Delete request", arg({"mode": "delete", "user_hash": user})), ("call", "Delete", "swHistory"),
             ("code", "Report 3", arg(after)), ("call", "Lab 3 (after delete)", "swLab"),
             ("code", "Collect", "return [{ json: { consent: $('Consent').first().json, lab1: $('Lab 1 (12 Aug)').first().json, "
                                 "lab2: $('Lab 2 (18 Oct)').first().json, deleted: $('Delete').first().json, "
                                 "lab3: $('Lab 3 (after delete)').first().json } }];")]
    return chain("testLabHistory", "TEST - Lab with history (consent, 3 reports, /delete)", inputs, steps)


PIPE_COLLECT = ("const ins = $('Inputs').all();\nreturn $input.all().map((r, i) => ({ json: { id: ins[i].json.id, "
                "outcome: r.json.outcome, route: r.json.route, writer: r.json.writer, rewrites: r.json.rewrites, urgent: r.json.urgent, "
                "has_audio: r.json.has_audio, audio_size: r.binary && r.binary.audio ? (r.binary.audio.fileSize || 'yes') : null, "
                "reply_html: r.json.reply_html, voice_script: r.json.voice_script } }));")


def pipeline_commands():
    """SW_Pipeline without a document and without a model: commands, wrong inputs, /remember and /delete on the real database."""
    a, b = "testhashCMD001", "testhashCMD002"
    items = [{"id": "C01-start", "kind": "start"}, {"id": "C02-help", "kind": "help"}, {"id": "C03-text", "kind": "text"},
             {"id": "C04-sticker", "kind": "unsupported"}, {"id": "C05-too-big", "kind": "file_too_big"},
             {"id": "C06-wrong-type", "kind": "bad_file_type"},
             {"id": "C07-file-not-attached", "kind": "file", "user_hash": a, "mime_type": "image/jpeg"},
             {"id": "C08-remember", "kind": "remember", "user_hash": a}, {"id": "C09-remember-no-user", "kind": "remember"},
             {"id": "C10-delete", "kind": "delete", "user_hash": a}, {"id": "C11-delete-again", "kind": "delete", "user_hash": a},
             {"id": "C12-delete-nobody", "kind": "delete", "user_hash": b}, {"id": "C13-unknown-kind", "kind": "hack"}]
    return chain("testPipelineCommands", "TEST - Pipeline: commands and wrong inputs (no model)", items,
                 [("call", "Pipeline", "swPipeline"), ("code", "Collect", PIPE_COLLECT)])


def pipeline_documents(wf_id, name, docs, sub_id="swPipeline", collect=None, timeout=1800):
    """SW_Pipeline on real files from test_set/documents (read inside the container). docs: [(id, file, user_hash|None)]."""
    inputs = [{"id": i, "file": f, "user_hash": u} for i, f, u in docs]
    nodes = [{"parameters": {}, "id": "00000000-0000-4000-8000-000000000001", "name": "Click Execute workflow",
              "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0, 0]},
             {"parameters": {"jsCode": "return " + json.dumps([{"json": i} for i in inputs]) + ";"},
              "id": "00000000-0000-4000-8000-000000000002", "name": "Inputs", "type": "n8n-nodes-base.code", "typeVersion": 2,
              "position": [220, 0]},
             {"parameters": {"fileSelector": "={{ '/home/node/test_set/documents/' + $json.file }}", "options": {}},
              "id": "00000000-0000-4000-8000-000000000003", "name": "Read file", "type": "n8n-nodes-base.readWriteFile",
              "typeVersion": 1.1, "position": [440, 0]},
             {"parameters": {"jsCode": "const ins = $('Inputs').all();\nreturn $input.all().map((it, i) => ({ json: { kind: 'file', "
                                       "user_hash: ins[i].json.user_hash || null }, binary: it.binary }));"},
              "id": "00000000-0000-4000-8000-000000000004", "name": "As a Telegram file", "type": "n8n-nodes-base.code",
              "typeVersion": 2, "position": [660, 0]},
             {"parameters": {"source": "database", "workflowId": {"__rl": True, "value": sub_id, "mode": "id"},
                             "mode": "each", "options": {}},
              "id": "00000000-0000-4000-8000-000000000005", "name": "Pipeline", "type": "n8n-nodes-base.executeWorkflow",
              "typeVersion": 1.2, "position": [880, 0]},
             {"parameters": {"jsCode": collect or PIPE_COLLECT}, "id": "00000000-0000-4000-8000-000000000006", "name": "Collect",
              "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [1100, 0]}]
    names = [n["name"] for n in nodes]
    conns = {a: {"main": [[{"node": b, "type": "main", "index": 0}]]} for a, b in zip(names, names[1:])}
    return {"id": wf_id, "name": name, "active": False, "settings": {"executionOrder": "v1", "executionTimeout": timeout},
            "nodes": nodes, "connections": conns}



READER_COLLECT = ("const ins = $('Inputs').all();\nreturn $input.all().map((r, i) => ({ json: { id: ins[i].json.id, reading: r.json } }));")
DEV_DOCS = [f"RX-{n:03d}" for n in range(1, 8)] + [f"LAB-{n:03d}" for n in range(1, 7)]
TEST_DOCS = [f"RX-{n:03d}" for n in range(8, 13)] + [f"LAB-{n:03d}" for n in range(7, 12)]
BAD_DOCS = [f"{d}_{k}" for d in ("RX-001", "RX-002", "LAB-001") for k in ("angle", "blur", "shadow")]


def reader_tests():
    """The Reader alone on the test set (contract A out), to measure extraction through n8n: eval/extraction/run_reader_n8n.py."""
    png = lambda d: ("bad_photos/" + d + ".jpg") if "_" in d else (d + ".png")
    return [pipeline_documents("testReaderDev", "TEST - Reader: dev documents (model)", [(d, png(d), None) for d in DEV_DOCS], "swReader", READER_COLLECT),
            pipeline_documents("testReaderTest", "TEST - Reader: test documents (model)", [(d, png(d), None) for d in TEST_DOCS], "swReader", READER_COLLECT),
            pipeline_documents("testReaderBad", "TEST - Reader: blurred, angled, shadowed photos (model)", [(d, png(d), None) for d in BAD_DOCS], "swReader", READER_COLLECT)]


def make_tests():
    """All the TEST - / EVAL - workflows (generated, so they follow the files in the repository)."""
    ex = ROOT / "contracts" / "examples"
    reader_lab = json.loads((ex / "reader" / "expected_output_lab.json").read_text(encoding="utf-8"))
    router_in = json.loads((ex / "router" / "input.json").read_text(encoding="utf-8"))
    low = json.loads(json.dumps(router_in)); low["drugs"][0].update(name="Amoxicilin", confidence=0.55)
    cases = [router_in, reader_lab, low, {"error": "invalid_json"}, dict(router_in, legibility=0.3)]
    rx = {n: json.loads((ROOT / "test_set" / "ground_truth" / f"{n}.json").read_text(encoding="utf-8"))["drugs"]
          for n in ("RX-001", "RX-002")}
    tests = [caller("testRouter", "TEST - Router (5 cases)", "swRouter", cases),
             caller("testPharmRX001", "TEST - Pharmacist RX-001", "swPharmacist", [{"drugs": rx["RX-001"]}]),
             caller("testPharmRX002", "TEST - Pharmacist RX-002", "swPharmacist", [{"drugs": rx["RX-002"]}])]
    # Safety + Writer (cases written by scripts/safety/make_eval_cases.js; results: scripts/safety/run_eval.py)
    cases_dir = ROOT / "eval" / "safety" / "cases"
    pipe = json.loads((cases_dir / "pipeline_cases.json").read_text(encoding="utf-8"))
    finals = json.loads((cases_dir / "final_check_cases.json").read_text(encoding="utf-8"))
    tests += [pipeline("testSafetyWriter", "TEST - Safety + Writer (LAB-001, RX-002)",
                       [c for c in pipe if c["id"] in ("P3-LAB-001", "P2-RX-002")], "swWriter"),
              pipeline("evalPipelineV7", "EVAL - Safety + Writer v7 (8 cases)", pipe, "swWriter"),
              pipeline("evalPipelineV6", "EVAL - Safety + Writer v6 (8 cases)", pipe, "evalWriterV6"),
              chain("evalFinalCheck", "EVAL - Final check (15 messages)", [dict(c["input"], id=c["id"]) for c in finals],
                    [("call", "Safety final", "swSafety"),
                     ("code", "Collect", "const ins = $('Inputs').all();\nreturn $input.all().map((f, i) => "
                                         "({ json: { id: ins[i].json.id, final: f.json } }));")])]
    tests += reader_tests()
    tests += [history_tests(), lab_history_test(), pipeline_commands(),
              pipeline_documents("testPipeRX001", "TEST - Pipeline: prescription RX-001 (model)", [("RX-001", "RX-001.png", None)]),
              pipeline_documents("testPipeRX002", "TEST - Pipeline: prescription RX-002 (model)", [("RX-002", "RX-002.png", None)]),
              pipeline_documents("testPipeLAB001", "TEST - Pipeline: lab report LAB-001 (model)", [("LAB-001", "LAB-001.png", "testhashPIPE001")]),
              pipeline_documents("testPipeLAB001pdf", "TEST - Pipeline: lab report as PDF (model)", [("LAB-001-pdf", "LAB-001.pdf", None)]),
              # The 10 test documents in 3 groups: the n8n command line prints the whole execution, voice notes included (about 1 MB
              # each), and cuts it at 10 MB, so more than 4 documents per run cannot be read back.
              *[pipeline_documents(f"testPipeTestSet{i + 1}", f"TEST - Pipeline: test documents, group {i + 1} (model)",
                                   [(d, d + ".png", None) for d in docs], timeout=3600)
                for i, docs in enumerate((TEST_DOCS[:4], TEST_DOCS[4:7], TEST_DOCS[7:]))],
              pipeline_documents("testPipeBad", "TEST - Pipeline: blurred photos (model)",
                                 [("RX-001-blur", "bad_photos/RX-001_blur.jpg", None), ("LAB-001-blur", "bad_photos/LAB-001_blur.jpg", None)])]
    lab_cases = json.loads((ROOT / "eval" / "lab" / "cases" / "lab_cases.json").read_text(encoding="utf-8"))
    lab_collect = ("const ins = $('Inputs').all();\nreturn $input.all().map((r, i) => "
                   "({ json: { id: ins[i].json.id, contract_c: r.json } }));")
    for wf_id, name, sub in (("evalLabV2", "EVAL - Lab explanations (current prompt, 6 reports)", "swLab"),
                             ("evalLabV1Run", "EVAL - Lab explanations v1 (asma's prompt, 6 reports)", "evalLabV1")):
        tests.append(chain(wf_id, name, [{"id": c["id"], "tests": c["tests"]} for c in lab_cases],
                           [("call", "Lab", sub), ("code", "Collect", lab_collect)]))
    return tests


def reimport(names):
    """--only: re-import and republish a few workflows (file names without .json), keeping credentials and all else."""
    env = env_values()
    wanted = {rel: wf_id for rel, wf_id in {**SUBS, **MANUAL}.items() if Path(rel).stem in names}
    missing = set(names) - {Path(r).stem for r in wanted}
    if missing:
        sys.exit(f"not a workflow of this project: {sorted(missing)}")
    secrets = {"__TELEGRAM_BOT_TOKEN__": env.get("TELEGRAM_BOT_TOKEN"), "__USER_HASH_SECRET__": env.get("USER_HASH_SECRET")}
    keys = [env[n] for n in ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY{i}" for i in range(2, 10)] if env.get(n)]
    tmp = Path(tempfile.mkdtemp(prefix="n8n_setup_"))
    try:
        run("docker", "exec", "-u", "root", N8N, "rm", "-rf", "/tmp/wf")
        run("docker", "exec", N8N, "mkdir", "-p", "/tmp/wf")
        for rel, wf_id in wanted.items():
            w = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            w["id"] = wf_id
            text = json.dumps(w, ensure_ascii=False)
            if wf_id == "swReader" and "--reader-key" in sys.argv:        # which Gemini key the Reader uses (daily limit per key)
                text = text.replace('"id": "geminiKey4", "name": "Gemini - key 4"', '"id": "geminiKey%s", "name": "Gemini - key %s"' % ((sys.argv[sys.argv.index("--reader-key") + 1],) * 2))
            for n in range(len(keys) + 1, 10):
                text = text.replace(f'"id": "geminiKey{n}"', f'"id": "geminiKey{(n - 1) % len(keys) + 1}"')
            for k, v in secrets.items():
                if v and k in text:
                    text = text.replace(k, json.dumps(v)[1:-1])
            (tmp / f"{wf_id}.json").write_text(text, encoding="utf-8")
            docker_cp(tmp / f"{wf_id}.json", f"/tmp/wf/{wf_id}.json")
        print("replaced:", n8n("import:workflow", "--separate", "--input=/tmp/wf").strip().splitlines()[-1])
        for rel, wf_id in wanted.items():
            if wf_id in SUBS.values():
                n8n("publish:workflow", f"--id={wf_id}", broker_port=5699)
        run("docker", "exec", "-u", "root", N8N, "rm", "-rf", "/tmp/wf")
    finally:
        for f in tmp.glob("*"):
            f.unlink()
        tmp.rmdir()
    restart_n8n()
    print("n8n restarted.")


def reimport_tests():
    """--tests: regenerate and import only the TEST - / EVAL - workflows (nothing is deleted, nothing published)."""
    tmp = Path(tempfile.mkdtemp(prefix="n8n_setup_"))
    try:
        for t in make_tests():
            (tmp / f"{t['id']}.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
        run("docker", "exec", "-u", "root", N8N, "rm", "-rf", "/tmp/wf")
        run("docker", "exec", N8N, "mkdir", "-p", "/tmp/wf")
        for f in tmp.glob("*.json"):
            docker_cp(f, f"/tmp/wf/{f.name}")
        print("tests:", n8n("import:workflow", "--separate", "--input=/tmp/wf").strip().splitlines()[-1])
        run("docker", "exec", "-u", "root", N8N, "rm", "-rf", "/tmp/wf")
    finally:
        for f in tmp.glob("*"):
            f.unlink()
        tmp.rmdir()
    restart_n8n()
    print("n8n restarted.")


def main():
    if "--help" in sys.argv or "-h" in sys.argv:       # without this guard "--help" started the full setup (found 19 Oct)
        print(__doc__)
        return
    if "--tests" in sys.argv:
        return reimport_tests()
    if "--only" in sys.argv:
        names = [a for a in sys.argv[sys.argv.index("--only") + 1:] if not a.startswith("--")]
        names = names[:names.index(sys.argv[sys.argv.index("--reader-key") + 1])] if "--reader-key" in sys.argv and sys.argv.index("--reader-key") > sys.argv.index("--only") else names
        return reimport(names)
    env = env_values()
    pg_user = env["PG_USER"]
    keys = [env[n] for n in ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY{i}" for i in range(2, 10)] if env.get(n)]
    if not keys:
        sys.exit("no GEMINI_API_KEY in .env")

    # sql/init only runs on an empty volume: apply the idempotent migrations to an existing database too.
    for mig in sorted((ROOT / "sql" / "migrations").glob("*.sql")):
        run("docker", "exec", "-i", PG, "psql", "-U", pg_user, "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-q",
            input=mig.read_text(encoding="utf-8"))
        print(f"0. database migration applied: {mig.name}")

    print(f"1. deleting all workflows and old credentials ({len(keys)} Gemini key(s) found)")
    # n8n 2.x keeps publish records that reference workflows: they go first.
    run("docker", "exec", PG, "psql", "-U", pg_user, "-d", "n8n", "-c",
        "begin; delete from workflow_published_version; delete from workflow_publish_history; "
        "delete from workflow_entity; delete from credentials_entity; commit;")

    tmp = Path(tempfile.mkdtemp(prefix="n8n_setup_"))
    try:
        creds = [{"id": f"geminiKey{i}", "name": f"Gemini - key {i}", "type": "googlePalmApi",
                  "data": {"host": "https://generativelanguage.googleapis.com", "apiKey": k}}
                 for i, k in enumerate(keys, 1)]
        creds.append({"id": "qdrantCredential", "name": "Qdrant - local", "type": "qdrantApi",
                      "data": {"qdrantUrl": "http://qdrant:6333", "apiKey": ""}})
        # SW_Voice calls the Gemini interactions endpoint with a header, not the Gemini node: key 1.
        creds.append({"id": "geminiTtsKey1", "name": "Gemini TTS - key 1", "type": "httpHeaderAuth",
                      "data": {"name": "x-goog-api-key", "value": keys[0]}})
        if env.get("TELEGRAM_BOT_TOKEN"):
            creds.append({"id": "telegramCredential", "name": "Telegram - MediExplain", "type": "telegramApi",
                          "data": {"accessToken": env["TELEGRAM_BOT_TOKEN"], "baseUrl": "https://api.telegram.org"}})
        else:
            print("   note: TELEGRAM_BOT_TOKEN is not in .env: the bot cannot send or receive until you add it and re-run this script.")
        # The application database (patient history): same Postgres container, database "mediexplain".
        # User and password are read from the RUNNING n8n container, because that is what the database accepts: a
        # container keeps the environment it was created with, so after editing PG_PASSWORD in .env (without
        # recreating the containers, which would lock n8n out of its own database) the file no longer matches.
        pg_pass = container_env(N8N, "DB_POSTGRESDB_PASSWORD") or env["PG_PASSWORD"]
        if pg_pass != env["PG_PASSWORD"]:
            print("   note: PG_PASSWORD in .env differs from the one the running containers were created with; "
                  "using the running one (see SETUP.md, section 11).")
        creds.append({"id": "postgresMediexplain", "name": "Postgres - mediexplain", "type": "postgres",
                      "data": {"host": "postgres", "port": 5432, "database": "mediexplain",
                               "user": container_env(N8N, "DB_POSTGRESDB_USER") or pg_user,
                               "password": pg_pass, "ssl": "disable", "maxConnections": 10,
                               "allowUnauthorizedCerts": False}})
        (tmp / "creds.json").write_text(json.dumps(creds), encoding="utf-8")
        docker_cp(tmp / "creds.json", "/tmp/creds.json")
        print("2.", n8n("import:credentials", "--input=/tmp/creds.json").strip().splitlines()[-1])
        run("docker", "exec", "-u", "root", N8N, "rm", "-f", "/tmp/creds.json")        # keys do not stay in the container
        (tmp / "creds.json").unlink()

        # workflows
        secrets = {"__TELEGRAM_BOT_TOKEN__": env.get("TELEGRAM_BOT_TOKEN"), "__USER_HASH_SECRET__": env.get("USER_HASH_SECRET")}
        for k, v in secrets.items():
            if not v:
                print(f"   note: {k.strip('_')} is not in .env: the workflows that need it will refuse to run.")
        for rel, wf_id in {**SUBS, **MANUAL}.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            w = json.loads(text)
            w["id"] = wf_id
            text = json.dumps(w, ensure_ascii=False)
            # A workflow may name "Gemini - key 4" while .env holds fewer keys: use an existing one rather than fail.
            for n in range(len(keys) + 1, 10):
                text = text.replace(f'"id": "geminiKey{n}"', f'"id": "geminiKey{(n - 1) % len(keys) + 1}"')
            for k, v in secrets.items():
                if v and k in text:
                    text = text.replace(k, json.dumps(v)[1:-1])
            (tmp / f"{wf_id}.json").write_text(text, encoding="utf-8")
        tests = make_tests()
        for t in tests:
            (tmp / f"{t['id']}.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")

        run("docker", "exec", N8N, "rm", "-rf", "/tmp/wf")
        run("docker", "exec", N8N, "mkdir", "-p", "/tmp/wf")
        for f in tmp.glob("*.json"):
            docker_cp(f, f"/tmp/wf/{f.name}")
        print("3.", n8n("import:workflow", "--separate", "--input=/tmp/wf").strip().splitlines()[-1])
        for wf_id in SUBS.values():
            n8n("publish:workflow", f"--id={wf_id}", broker_port=5699)
        run("docker", "exec", "-u", "root", N8N, "rm", "-rf", "/tmp/wf")      # the imported copies hold the two secrets
    finally:
        for f in tmp.glob("*"):
            f.unlink()
        tmp.rmdir()

    restart_n8n()
    print("4. n8n restarted. Open http://localhost:5679 (or the port in docker-compose) -> Workflows.")


if __name__ == "__main__":
    main()
