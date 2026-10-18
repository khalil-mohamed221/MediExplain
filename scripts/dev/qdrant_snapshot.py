#!/usr/bin/env python3
"""Save / restore a Qdrant collection as ONE file (medo, Person 1).

Why: embedding the corpora costs Gemini free-tier quota (1,000 embeddings/day per key). Whoever has a finished
collection saves it to a file; everyone else restores it in seconds instead of re-embedding.
The same embedding model (gemini-embedding-001, 3072 dimensions) must be used for the queries in n8n.

Usage:
    python scripts/dev/qdrant_snapshot.py save    drugs_sections            -> backups/qdrant/drugs_sections.snapshot
    python scripts/dev/qdrant_snapshot.py restore drugs_sections            (reads the same file)
    python scripts/dev/qdrant_snapshot.py restore drugs_sections path/to/file.snapshot

`restore` REPLACES the collection if it already exists. Qdrant address: QDRANT_URL or http://localhost:$QDRANT_PORT
(.env), default 6333. Snapshot files are in backups/ (git-ignored): share them by drive/USB, not by git.
"""
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def env(name, default=None):
    import os
    if os.environ.get(name):
        return os.environ[name]
    dotenv = ROOT / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip()
    return default


QDRANT = (env("QDRANT_URL") or f"http://localhost:{env('QDRANT_PORT', '6333')}").rstrip("/")


def request(method, path, body=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(QDRANT + path, data=data, method=method, headers={"Content-Type": ctype} if data else {})
    try:
        return urllib.request.urlopen(req, timeout=900)
    except urllib.error.HTTPError as e:
        sys.exit(f"Qdrant answered {e.code} for {method} {path}: {e.read()[:300]!r}")
    except urllib.error.URLError as e:
        sys.exit(f"Cannot reach Qdrant at {QDRANT} ({e.reason}). Is the stack running? docker compose up -d")


def count(collection):
    return json.load(request("POST", f"/collections/{collection}/points/count", {"exact": True}))["result"]["count"]


def save(collection):
    snap = json.load(request("POST", f"/collections/{collection}/snapshots"))["result"]["name"]
    out = ROOT / "backups" / "qdrant" / f"{collection}.snapshot"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(request("GET", f"/collections/{collection}/snapshots/{snap}").read())
    request("DELETE", f"/collections/{collection}/snapshots/{snap}").read()      # keep Qdrant's own storage clean
    print(f"saved {out.relative_to(ROOT)}  ({out.stat().st_size // 1024} KB, {count(collection)} points)")


def restore(collection, file=None):
    src = Path(file) if file else ROOT / "backups" / "qdrant" / f"{collection}.snapshot"
    if not src.exists():
        sys.exit(f"file not found: {src}")
    boundary = uuid.uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="snapshot"; filename="{src.name}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n").encode()
    payload = head + src.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    request("POST", f"/collections/{collection}/snapshots/upload?priority=snapshot&wait=true", raw=payload,
            ctype=f"multipart/form-data; boundary={boundary}").read()
    print(f"restored {collection}: {count(collection)} points")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("save", "restore"):
        sys.exit(__doc__)
    save(sys.argv[2]) if sys.argv[1] == "save" else restore(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
