"""Run the Reader alone, through n8n, on a group of test documents and save one contract-A file per document (Person 1, medo).

    python eval/extraction/run_reader_n8n.py <dev|test|bad> [run name]      -> eval/extraction/runs/<run name>/<ID>.json

dev = RX-001..007 + LAB-001..006 (13 documents), test = RX-008..012 + LAB-007..011 (10), bad = the 9 degraded photos of P2's.
Each document costs one request of `gemini-3.8-flash` (20 a day per key): switch the Reader's key between groups with
`python scripts/dev/n8n_local_setup.py --only SW_Reader --reader-key 2`. The files have the shape P2's scorer reads:
`python eval/extraction/score_extraction.py eval/extraction/runs/<run name> test_set/ground_truth`.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lab"))
from n8n_run import execute  # noqa: E402

WORKFLOWS = {"dev": "testReaderDev", "test": "testReaderTest", "bad": "testReaderBad"}


def main():
    group = sys.argv[1] if len(sys.argv) > 1 else "dev"
    if group not in WORKFLOWS:
        sys.exit(f"one of {sorted(WORKFLOWS)}")
    name = sys.argv[2] if len(sys.argv) > 2 else "v3_n8n"
    items, _ = execute(WORKFLOWS[group], "Collect")
    out = ROOT / "eval" / "extraction" / "runs" / name
    out.mkdir(parents=True, exist_ok=True)
    for it in items:
        (out / f"{it['id']}.json").write_text(json.dumps(it["reading"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        r = it["reading"]
        print(f"{it['id']:16s}", "ERROR " + str(r.get("error")) if r.get("error") else f"{r.get('doc_type_guess')} drugs={len(r.get('drugs', []))} tests={len(r.get('tests', []))} legibility={r.get('legibility')}")
    print(f"{len(items)} saved to eval/extraction/runs/{name}/")


if __name__ == "__main__":
    main()
