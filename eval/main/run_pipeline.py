"""Run one of the TEST - Pipeline workflows in the local n8n and save what came out (Person 1, medo).

    python eval/main/run_pipeline.py commands            no model, no quota: commands, wrong inputs, /remember, /delete
    python eval/main/run_pipeline.py RX001 | RX002 | LAB001 | LAB001pdf | bad     one document each, uses the models
    python eval/main/run_pipeline.py testset1 | testset2 | testset3     the 10 test documents in 3 groups (4 + 3 + 3; about 5 minutes each;
                                                                          the Reader needs 15 requests of gemini-3.8-flash in all: switch its key between groups)

Saves eval/main/runs/<name>.json with every case's reply, the route, the writer source, rewrites, the seconds it took and
whether a voice note came back. Scoring the saved runs needs no model: python eval/main/score_pipeline.py
Needs: the stack running and  python scripts/dev/n8n_local_setup.py  done.
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lab"))
from n8n_run import execute  # noqa: E402

WORKFLOWS = {"commands": "testPipelineCommands", "RX001": "testPipeRX001", "RX002": "testPipeRX002", "LAB001": "testPipeLAB001",
             "LAB001pdf": "testPipeLAB001pdf", "bad": "testPipeBad", "testset1": "testPipeTestSet1", "testset2": "testPipeTestSet2", "testset3": "testPipeTestSet3"}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "commands"
    if name not in WORKFLOWS:
        sys.exit(f"unknown test '{name}'; one of {sorted(WORKFLOWS)}")
    t0 = time.time()
    items, data = execute(WORKFLOWS[name], "Collect")
    seconds = round(time.time() - t0, 1)
    out = ROOT / "eval" / "main" / "runs"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps({"workflow": WORKFLOWS[name], "seconds_total": seconds, "cases": items},
                                                 indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for it in items:
        print(f"{it['id']:24s} {str(it.get('outcome')):20s} route={it.get('route')} writer={it.get('writer')} "
              f"rewrites={it.get('rewrites')} audio={it.get('has_audio')}")
    print(f"{seconds} s for {len(items)} case(s) -> eval/main/runs/{name}.json")


if __name__ == "__main__":
    main()
