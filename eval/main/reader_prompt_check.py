"""Does the Reader prompt make the model write the keys contract A needs? (Person 1, medo; found on 18 Oct when the first
lab report through MAIN came back as "confirm" with every name and value empty.)

Calls the Gemini API directly with the Reader's prompt and a test document, N times, and checks each answer the way the
Reader's Code node does (keys name / value / unit; a value must be a number, or text that is exactly a number).

    python eval/main/reader_prompt_check.py <old|new> <doc> <n> <key env name>      e.g.  old LAB-001.png 5 GEMINI_API_KEY

"old" = the prompt as P2 delivered it (git history of workflows/SW_Reader.json); "new" = the prompt now in the workflow.
Each answer is saved under eval/main/runs/reader_prompt/ (raw model text), so the numbers can be re-scored without the model.
One call uses one of the 20 daily gemini-3.8-flash requests of that key.
"""
import base64
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "eval" / "main" / "runs" / "reader_prompt"


def env():
    out = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Z0-9_]+)=(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def prompt_of(which):
    if which == "new":
        wf = json.loads((ROOT / "workflows" / "SW_Reader.json").read_text(encoding="utf-8"))
    else:       # the version P2 delivered: the first commit that has the file
        first = subprocess.run(["git", "log", "--diff-filter=A", "--format=%h", "--", "workflows/SW_Reader.json"], cwd=ROOT,
                               capture_output=True, text=True).stdout.split()[-1]
        wf = json.loads(subprocess.run(["git", "show", f"{first}:workflows/SW_Reader.json"], cwd=ROOT, capture_output=True,
                                       encoding="utf-8").stdout)
    return next(n for n in wf["nodes"] if n["name"] == "Analyze an image")["parameters"]["text"]


def score(raw, truth):
    """(parsed?, all rows have a name and a numeric value, values equal the ground truth)."""
    try:
        d = json.loads(re.sub(r"```(?:json)?", "", raw).strip())
    except ValueError:
        return False, False, False
    num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else (float(v) if isinstance(v, str) and re.fullmatch(r"-?\d+(\.\d+)?", v.strip()) else None)
    rows = d.get("tests", []) if isinstance(d, dict) else []
    # the Code node accepts name / test / test_name and value / result: score what it would get
    ok_keys = bool(rows) and all((r.get("name") or r.get("test") or r.get("test_name")) and num(r.get("value", r.get("result"))) is not None for r in rows)
    ok_truth = ok_keys and len(rows) == len(truth) and all(num(r.get("value", r.get("result"))) == t["value"] for r, t in zip(rows, truth))
    return True, ok_keys, ok_truth


def main():
    which, doc, n, key = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    e = env()
    path = ROOT / "test_set" / "documents" / doc
    mime = "application/pdf" if doc.endswith(".pdf") else "image/png" if doc.endswith(".png") else "image/jpeg"
    gt = ROOT / "test_set" / "ground_truth" / (path.stem.split("_")[0] + ".json")
    truth = json.loads(gt.read_text(encoding="utf-8")).get("tests", [])
    prompt, data = prompt_of(which), base64.b64encode(path.read_bytes()).decode()
    OUT.mkdir(parents=True, exist_ok=True)
    tally = [0, 0, 0, 0]
    for k in range(n):
        body = {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": mime, "data": data}}]}],
                "generationConfig": {"maxOutputTokens": 16384}}
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
                                     data=json.dumps(body).encode(), headers={"x-goog-api-key": e[key], "Content-Type": "application/json"})
        raw = None
        for attempt in range(2):                      # a per-minute limit (429) clears within a minute: wait once and retry
            try:
                r = json.loads(urllib.request.urlopen(req, timeout=240).read())
                raw = r["candidates"][0]["content"]["parts"][0]["text"]
                break
            except Exception as ex:
                print(f"call {k + 1}: {getattr(ex, 'code', ex)}")
                if attempt == 0 and getattr(ex, "code", None) == 429:
                    time.sleep(65)
        if raw is None:
            continue                                   # quota, network: reported above, not counted
        (OUT / f"{which}_{path.stem}_{k + 1}.txt").write_text(raw, encoding="utf-8", newline="\n")
        parsed, keys_ok, truth_ok = score(raw, truth)
        tally = [tally[0] + 1, tally[1] + parsed, tally[2] + keys_ok, tally[3] + (truth_ok if truth else keys_ok)]
        print(f"call {k + 1}: parsed={parsed} keys+numbers ok={keys_ok} equal to ground truth={truth_ok}")
    print(f"{which} prompt, {doc}: {tally[0]} answers, parsed {tally[1]}, usable keys {tally[2]}, equal to ground truth {tally[3]}")


if __name__ == "__main__":
    main()
