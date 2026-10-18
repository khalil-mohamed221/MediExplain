#!/usr/bin/env python3
"""Reset the LOCAL n8n test instance and load the current workflows (medo, Person 1).

What it does (docker container names from docker-compose, project "mediexplain"):
  1. deletes every workflow in the local n8n database (a dev database - never run this on a shared server);
  2. (re)creates the credentials from .env:  "Gemini - key 1..3" (GEMINI_API_KEY, GEMINI_API_KEY2, ...) and
     "Qdrant - local". Keys go through a temporary file inside the container that is removed right after;
  3. imports SW_Router and SW_Pharmacist from workflows/ and PUBLISHES them (n8n 2.x only calls published
     sub-workflows), plus three clearly named test workflows you can run by hand in the n8n screen:
        TEST - Router (5 cases) / TEST - Pharmacist RX-001 / TEST - Pharmacist RX-002
  4. restarts n8n.

Usage:   python scripts/dev/n8n_local_setup.py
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
}


def run(*cmd, check=True, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**__import__("os").environ, "MSYS_NO_PATHCONV": "1"}, **kw)
    if check and r.returncode:
        sys.exit(f"command failed: {' '.join(cmd[:4])}...\n{(r.stdout + r.stderr)[-600:]}")
    return r.stdout


def env_values():
    out = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Z0-9_]+)=(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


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


def main():
    env = env_values()
    pg_user = env["PG_USER"]
    keys = [env[n] for n in ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY{i}" for i in range(2, 10)] if env.get(n)]
    if not keys:
        sys.exit("no GEMINI_API_KEY in .env")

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
        (tmp / "creds.json").write_text(json.dumps(creds), encoding="utf-8")
        docker_cp(tmp / "creds.json", "/tmp/creds.json")
        print("2.", n8n("import:credentials", "--input=/tmp/creds.json").strip().splitlines()[-1])
        run("docker", "exec", "-u", "root", N8N, "rm", "-f", "/tmp/creds.json")        # keys do not stay in the container
        (tmp / "creds.json").unlink()

        # workflows
        for rel, wf_id in SUBS.items():
            w = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            w["id"] = wf_id
            (tmp / f"{wf_id}.json").write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")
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
        for t in tests:
            (tmp / f"{t['id']}.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")

        run("docker", "exec", N8N, "rm", "-rf", "/tmp/wf")
        run("docker", "exec", N8N, "mkdir", "-p", "/tmp/wf")
        for f in tmp.glob("*.json"):
            docker_cp(f, f"/tmp/wf/{f.name}")
        print("3.", n8n("import:workflow", "--separate", "--input=/tmp/wf").strip().splitlines()[-1])
        for wf_id in SUBS.values():
            n8n("publish:workflow", f"--id={wf_id}", broker_port=5699)
    finally:
        for f in tmp.glob("*"):
            f.unlink()
        tmp.rmdir()

    run("docker", "restart", N8N)
    print("4. n8n restarted. Open http://localhost:5679 (or the port in docker-compose) -> Workflows.")


if __name__ == "__main__":
    main()
