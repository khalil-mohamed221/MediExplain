"""Run a workflow of the local n8n from the command line and return the items of one node (helper for the Lab /
History evaluations; Person 4's pieces, built by medo).  Needs the docker compose stack and
scripts/dev/n8n_local_setup.py run first.

    python scripts/lab/n8n_run.py <workflow id> [node name]     prints the items of the node as JSON
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def execute(wf_id, node="Collect"):
    """Execute workflow `wf_id` (n8n CLI) and return (items of `node`, whole resultData)."""
    r = subprocess.run(["docker", "compose", "exec", "-T", "-e", "N8N_RUNNERS_BROKER_PORT=5699", "n8n", "n8n", "execute",
                        f"--id={wf_id}", "--rawOutput"], cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace")
    out = r.stdout
    start = out.find("\n{")
    if start < 0:
        sys.exit(f"no execution JSON in the output:\n{(out + r.stderr)[-1500:]}")
    # n8n may print log lines after the JSON: read only the first JSON value.
    data = json.JSONDecoder().raw_decode(out[start + 1:])[0]["data"]["resultData"]
    if data.get("error"):
        sys.exit(f"execution failed: {json.dumps(data['error'])[:1500]}")
    runs = data["runData"].get(node)
    if not runs:
        sys.exit(f"node '{node}' did not run; nodes that ran: {list(data['runData'])}")
    return [i["json"] for i in runs[0]["data"]["main"][0]], data


if __name__ == "__main__":
    items, _ = execute(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "Collect")
    print(json.dumps(items, indent=1, ensure_ascii=False))
