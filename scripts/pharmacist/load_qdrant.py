"""Embed the chunks with Gemini and load Qdrant collections drugs_fixed and drugs_sections (Person 3, step 4).

Same embedding model as the queries in n8n: Gemini gemini-embedding-001, no task type, default size
(the n8n "Embeddings Google Gemini" node sends exactly that). Never mix models: if you change it,
delete both collections and load again.

Resumable: points already in Qdrant are skipped, so a free-tier quota error loses nothing - run it again.
Payload = {"content": text, "metadata": {...}}: the layout n8n's Qdrant Vector Store node reads.

Usage:  python scripts/pharmacist/load_qdrant.py [drugs_fixed|drugs_sections ...]
Env:    GEMINI_API_KEY (or in .env), QDRANT_URL (default http://localhost:6333)
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHUNKS = ROOT / "data" / "chunks"
MODEL = "gemini-embedding-001"
BATCH = 50          # ~17k tokens per request: stays under the free tier's tokens-per-minute limit


def env(name, default=None):
    if os.environ.get(name):
        return os.environ[name]
    dotenv = ROOT / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip()
    return default


QDRANT = env("QDRANT_URL", "http://localhost:6333").rstrip("/")


def call(method, url, body=None, headers=None, tries=10):
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404 and method == "GET":
                return None
            text = e.read().decode(errors="replace")
            if e.code in (429, 500, 503) and attempt < tries - 1:
                # Free tier = per-minute limits: wait what Google asks (retryDelay), at least 30 s.
                m = re.search(r'"retryDelay":\s*"(\d+)', text)
                wait = max(30, int(m.group(1)) + 5 if m else 60)
                if wait > 300:     # hours, not seconds: the DAILY quota is used up
                    sys.exit(f"Daily quota used up (Google asks to wait {wait // 3600} h). "
                             "Everything loaded so far is kept: run this script again after the reset.")
                print(f"   HTTP {e.code}, waiting {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise RuntimeError(f"{method} {url.split('?')[0]} -> {e.code}: {text[:300]}") from None


def embed(texts, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:batchEmbedContents"
    body = {"requests": [{"model": f"models/{MODEL}", "content": {"parts": [{"text": t}]}} for t in texts]}
    return [e["values"] for e in call("POST", url, body, {"x-goog-api-key": key})["embeddings"]]


def existing_ids(name):
    ids, offset = set(), None
    while True:
        body = {"limit": 1000, "with_payload": False, "with_vector": False, **({"offset": offset} if offset else {})}
        res = call("POST", f"{QDRANT}/collections/{name}/points/scroll", body)["result"]
        ids |= {p["id"] for p in res["points"]}
        offset = res.get("next_page_offset")
        if not offset:
            return ids


def ensure_collection(name, size):
    if call("GET", f"{QDRANT}/collections/{name}") is None:
        call("PUT", f"{QDRANT}/collections/{name}", {"vectors": {"size": size, "distance": "Cosine"}})
        for field in ("metadata.drug_generic", "metadata.section", "metadata.sections"):
            call("PUT", f"{QDRANT}/collections/{name}/index", {"field_name": field, "field_schema": "keyword"})
        print(f"created {name} (size {size})")


def load(name, key):
    rows = [json.loads(l) for l in (CHUNKS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]
    have = existing_ids(name) if call("GET", f"{QDRANT}/collections/{name}") else set()
    todo = [r for r in rows if r["id"] not in have]
    print(f"{name}: {len(rows)} chunks, {len(have)} already loaded, {len(todo)} to embed")
    for i in range(0, len(todo), BATCH):
        part = todo[i:i + BATCH]
        vectors = embed([r["text"] for r in part], key)
        ensure_collection(name, len(vectors[0]))
        points = [{"id": r["id"], "vector": v, "payload": {"content": r["text"], "metadata": r["metadata"]}}
                  for r, v in zip(part, vectors)]
        call("PUT", f"{QDRANT}/collections/{name}/points?wait=true", {"points": points})
        print(f"   {min(i + BATCH, len(todo))}/{len(todo)}", flush=True)
    count = call("POST", f"{QDRANT}/collections/{name}/points/count", {"exact": True})["result"]["count"]
    print(f"{name}: {count} points in Qdrant")


def main():
    key = env("GEMINI_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set (environment or .env)")
    for name in sys.argv[1:] or ["drugs_sections", "drugs_fixed"]:
        load(name, key)


if __name__ == "__main__":
    main()
