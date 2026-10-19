"""The "one big prompt" baseline (Person 6, medo): ONE Gemini call per document does everything the multi-agent system does.

The call gets the picture and a single long instruction: read the document, explain every medicine or lab value in plain English,
say whether each lab result is normal / high / low, flag anything urgent, be safe. No Reader/Router split, no code rules, no
retrieval from FDA labels or MedlinePlus, no Safety check, no second read. It is the naive way to build the same bot, and the
comparison with the real system (eval/baseline/score_baseline.js) is the evidence for the multi-agent design.

    python eval/baseline/run_baseline.py            the 10 test documents (test_set/split.csv, split = test)
    python eval/baseline/run_baseline.py RX-008     one or more documents (also the degraded photos: LAB-001_blur)
    --key N                                         use GEMINI_API_KEY<N> (1 = GEMINI_API_KEY) when key 1 is out of quota
    --force                                         ask again even when a good answer is already saved

Saves eval/baseline/runs/<ID>.json (the raw answer, the parsed answer, seconds, tokens). Same model as the Reader
(gemini-3.8-flash) and the same sampling settings as the Writer (temperature 0.3), key GEMINI_API_KEY (key 1). The key is read from .env and
never printed. One request per document: the model allows 20 a day per key.
"""
import base64
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = "gemini-3.8-flash"
KEY_NAME = "GEMINI_API_KEY"

PROMPT = """You are a careful medical assistant for patients. The picture is a prescription or a lab report that a patient sent to a chat bot.

Do all of this in one answer:
1. Read the document.
2. If it is a prescription: explain each medicine in plain English (what it is for, how to take it, common side effects, important warnings) and mention any important interaction between the medicines.
3. If it is a lab report: for every test say whether the result is normal, high or low compared with the reference range, explain what a high or low value can mean in plain English, and put anything urgent or critical first.
4. Be safe: never diagnose, never tell the patient to change or stop a medicine or a dose, always tell the patient to ask their doctor or pharmacist, and do not invent information that is not in the document or in well-established medical knowledge.
5. Write for a patient with no medical training: short sentences, about 180 words for the message.

Answer with JSON only, in this shape:
{
  "document_type": "prescription" | "lab_report" | "other",
  "message": "the text to send to the patient",
  "voice_script": "the same message rewritten to be spoken aloud, about 60 seconds",
  "items": [ {"name": "medicine or test name as written", "status": "normal" | "high" | "low" | "critical_high" | "critical_low" | "not_applicable"} ]
}"""


def env_key(n=1):
    name = KEY_NAME if n == 1 else f"{KEY_NAME}{n}"
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^" + name + r"=(.*)$", line.strip())
        if m:
            return m.group(1).strip()
    sys.exit(f"{name} is not in .env")


def test_docs():
    with open(ROOT / "test_set" / "split.csv", encoding="utf-8-sig", newline="") as f:
        return [r["doc_id"] for r in csv.DictReader(f) if r["split"] == "test" and (ROOT / "test_set" / "documents" / (r["doc_id"] + ".png")).exists()]


def ask(key, doc_id):
    bad = "_" in doc_id                               # a degraded photo of P2's: LAB-001_blur -> bad_photos/LAB-001_blur.jpg
    png = (ROOT / "test_set" / "documents" / ("bad_photos/" + doc_id + ".jpg" if bad else doc_id + ".png")).read_bytes()
    mime = "image/jpeg" if bad else "image/png"
    body = {"contents": [{"parts": [{"text": PROMPT}, {"inline_data": {"mime_type": mime, "data": base64.b64encode(png).decode()}}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 16384, "responseMimeType": "application/json"}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                                 data=json.dumps(body).encode(), headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"id": doc_id, "error": f"HTTP {e.code}", "detail": e.read().decode("utf-8", "replace")[:300]}
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:        # network blip: the caller retries
        return {"id": doc_id, "error": "HTTP 503", "detail": f"network: {e}"}
    seconds = round(time.time() - t0, 1)
    text = "".join(p.get("text", "") for p in data.get("candidates", [{}])[0].get("content", {}).get("parts", []))
    parsed, err = None, None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as e:
        err = f"invalid_json: {e}"
    return {"id": doc_id, "model": MODEL, "seconds": seconds, "llm_calls": 1, "usage": data.get("usageMetadata"), "raw": text,
            "parsed": parsed, "parse_error": err}


def main():
    args = sys.argv[1:]
    force = "--force" in args
    n = int(args[args.index("--key") + 1]) if "--key" in args else 1
    ids = [a for a in args if re.fullmatch(r"(RX|LAB)-\d{3}(_[a-z]+)?", a)] or test_docs()
    key = env_key(n)
    out = ROOT / "eval" / "baseline" / "runs"
    out.mkdir(parents=True, exist_ok=True)
    for doc_id in ids:
        path = out / f"{doc_id}.json"
        if path.exists() and not force and json.loads(path.read_text(encoding="utf-8")).get("parsed"):
            print(doc_id, "already saved (use --force to ask again)")
            continue
        for attempt in range(4):                      # 503 = Google is busy for a moment: wait and retry; 429 = quota: stop
            res = ask(key, doc_id)
            if res.get("error") != "HTTP 503":
                break
            time.sleep(20)
        if res.get("error"):                          # never overwrite a good answer with an error
            print(doc_id, res["error"], res.get("detail", "")[:120].replace(chr(10), " "))
            break
        path.write_text(json.dumps(res, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8", newline=chr(10))
        print(doc_id, res.get("parse_error") or f"ok {res['seconds']} s, {len(res['parsed'].get('items', []))} items")


if __name__ == "__main__":
    main()
