"""Run the n8n workflow `EVAL - Retrieval` and save its results (Person 1 / P6, medo).

    python eval/retrieval/run_retrieval.py [name]        -> eval/retrieval/runs/<name>.json   (default: run1)

Needs: the stack running, `python scripts/dev/n8n_local_setup.py` done, and the three collections complete in Qdrant
(drugs_sections 1508, drugs_fixed 1377, lab_guides 171). Uses 40 of the daily 1,000 embeddings of one key.
Then: python eval/retrieval/score_retrieval.py
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lab"))
from n8n_run import execute  # noqa: E402

EXPECTED = {"drugs_sections": 1508, "drugs_fixed": 1377, "lab_guides": 171}


def qdrant_counts():
    port = "6334"
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("QDRANT_PORT="):
            port = line.split("=", 1)[1].strip()
    out = {}
    for c in EXPECTED:
        with urllib.request.urlopen(f"http://localhost:{port}/collections/{c}/points/count", data=b'{"exact":true}', timeout=20) as r:
            out[c] = json.load(r)["result"]["count"]
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "run1"
    counts = qdrant_counts()
    short = {c: f"{n} of {EXPECTED[c]}" for c, n in counts.items() if n != EXPECTED[c]}
    if short:
        print(f"WARNING: collections not complete ({short}): the numbers of the incomplete collection are not comparable.")
    rows, _ = execute("evalRetrieval", "Collect")
    out = ROOT / "eval" / "retrieval" / "runs"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps({"saved": time.strftime("%Y-%m-%d %H:%M"), "collections": counts, "rows": rows},
                                                 indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} searches saved to eval/retrieval/runs/{name}.json")


if __name__ == "__main__":
    main()
