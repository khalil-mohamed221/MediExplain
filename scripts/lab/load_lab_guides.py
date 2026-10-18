"""Embed data/corpus/lab_guides.jsonl (171 MedlinePlus records, P4) with Gemini and load the Qdrant collection
`lab_guides` (built by medo; same method as scripts/pharmacist/load_qdrant.py, whose key rotation, resume and quota
handling it reuses).

Same embedding model as the Lab agent's search in n8n: gemini-embedding-001, no task type, default size (3,072).
Resumable: records already in Qdrant are skipped. Payload = {"content": text, "metadata": {...}}: the layout n8n's
Qdrant Vector Store node reads. Point id = uuid5(test_name|section), so loading twice never duplicates.
Free tier: 1,000 embeddings per key per day; this needs 171.

Usage:  python scripts/lab/load_lab_guides.py          (Env: GEMINI_API_KEY[2,3..] and QDRANT_PORT in .env)
"""
import importlib.util
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("load_qdrant", ROOT / "scripts" / "pharmacist" / "load_qdrant.py")
lq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lq)

COLLECTION = "lab_guides"
CORPUS = ROOT / "data" / "corpus" / "lab_guides.jsonl"
BATCH = 40          # ~600 tokens per record: stays under the free tier's tokens-per-minute limit


def point_id(rec):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"mediexplain/lab_guides/{rec['test_name']}|{rec['section']}"))


def main():
    keys = lq.gemini_keys()
    if not keys:
        sys.exit("GEMINI_API_KEY is not set (environment or .env)")
    rows = [json.loads(l) for l in CORPUS.read_text(encoding="utf-8").splitlines() if l.strip()]
    exists = lq.call("GET", f"{lq.QDRANT}/collections/{COLLECTION}") is not None
    have = lq.existing_ids(COLLECTION) if exists else set()
    todo = [r for r in rows if point_id(r) not in have]
    print(f"{len(keys)} Gemini key(s); {COLLECTION}: {len(rows)} records, {len(have)} already loaded, {len(todo)} to embed")
    for i in range(0, len(todo), BATCH):
        part = todo[i:i + BATCH]
        vectors = lq.embed([r["text"] for r in part], keys)
        if lq.call("GET", f"{lq.QDRANT}/collections/{COLLECTION}") is None:
            lq.call("PUT", f"{lq.QDRANT}/collections/{COLLECTION}", {"vectors": {"size": len(vectors[0]), "distance": "Cosine"}})
            for field in ("metadata.test_name", "metadata.section"):
                lq.call("PUT", f"{lq.QDRANT}/collections/{COLLECTION}/index", {"field_name": field, "field_schema": "keyword"})
            print(f"created {COLLECTION} (size {len(vectors[0])})")
        points = [{"id": point_id(r), "vector": v, "payload": {"content": r["text"], "metadata": {
            "test_name": r["test_name"], "section": r["section"], "heading": r["heading"],
            "page_title": r["page_title"], "url": r["url"]}}} for r, v in zip(part, vectors)]
        lq.call("PUT", f"{lq.QDRANT}/collections/{COLLECTION}/points?wait=true", {"points": points})
        print(f"   {min(i + BATCH, len(todo))}/{len(todo)}", flush=True)
    count = lq.call("POST", f"{lq.QDRANT}/collections/{COLLECTION}/points/count", {"exact": True})["result"]["count"]
    print(f"{COLLECTION}: {count} points in Qdrant")


if __name__ == "__main__":
    main()
