"""Run the Lab explanation evaluation in the local n8n and save the runs (Person 4's piece, built by medo).
    python eval/lab/run_lab_eval.py v1        asma's LAB-v1 prompt through the same workflow (the "before")
    python eval/lab/run_lab_eval.py current   the prompt on prompts/LAB.md (latest ```text block) -> runs/<name>
    python eval/lab/run_lab_eval.py history_db    SW_History against the database (no model)  -> runs/history/
    python eval/lab/run_lab_eval.py lab_history   SW_Lab + SW_History: consent, 3 reports, /delete -> runs/history/
Saved to eval/lab/runs/<name>/<case>.json; score with python eval/lab/score_lab.py. Each run: 6 reports,
18 abnormal results, ~3 Gemini calls each (about 6 minutes on the free tier). Needs scripts/dev/n8n_local_setup.py first.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lab"))
from n8n_run import execute  # noqa: E402


def save(name, items):
    folder = ROOT / "eval" / "lab" / "runs" / "history"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"saved eval/lab/runs/history/{name}.json")


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "current"
    if which in ("history_db", "lab_history"):     # database / full-flow checks: python eval/lab/check_history.py
        items = execute({"history_db": "testHistory", "lab_history": "testLabHistory"}[which], "Collect")[0]
        save(which, items[0] if which == "lab_history" else items)      # lab_history is ONE item (a dict); history_db is a list of cases
        return
    wf = {"v1": "evalLabV1Run", "current": "evalLabV2"}.get(which)
    if not wf:
        sys.exit(__doc__)
    name = sys.argv[2] if len(sys.argv) > 2 else which
    items, _ = execute(wf, "Collect")
    folder = ROOT / "eval" / "lab" / "runs" / name
    folder.mkdir(parents=True, exist_ok=True)
    for it in items:
        (folder / f"{it['id']}.json").write_text(json.dumps(it, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"saved {len(items)} reports in {folder.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
