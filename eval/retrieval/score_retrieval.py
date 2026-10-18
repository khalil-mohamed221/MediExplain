"""Score a saved retrieval run (Person 1 / P6, medo). No model, no Qdrant: it reads what `run_retrieval.py` saved.

    python eval/retrieval/score_retrieval.py [eval/retrieval/runs/run1.json]

A retrieved chunk is CORRECT when its drug (or lab test) is the one the query is about AND the correct section is among the
sections the chunk covers (chunking A cuts across sections: a chunk lists every section it touches; chunking B has exactly one).
  Hit@k        share of queries with a correct chunk in the top k (k = 1, 4)
  MRR          mean of 1 / rank of the first correct chunk among the top 5 (0 when none)
  Precision@4  share of the top 4 chunks that are correct
  Drug hit@4   share of queries with a chunk of the right drug (any section) in the top 4: separates "found the right label"
               from "found the right part of it"
Out-of-corpus queries have no correct chunk: they are reported apart (top-1 similarity score).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONDITIONS = ["A raw", "A filtered", "B raw", "B filtered", "lab raw", "lab filtered"]


def correct(hit, row):
    return hit["drug"] == row["correct"] and row["section"] in (hit.get("sections") or [hit.get("section")])


def metrics(rows):
    n = len(rows)
    if not n:
        return None
    h1 = h4 = d4 = 0
    mrr = p4 = 0.0
    for r in rows:
        flags = [correct(h, r) for h in r["hits"]]
        h1 += bool(flags[:1] and flags[0])
        h4 += any(flags[:4])
        d4 += any(h["drug"] == r["correct"] for h in r["hits"][:4])
        first = next((i + 1 for i, f in enumerate(flags) if f), None)
        mrr += 1 / first if first else 0
        p4 += sum(flags[:4]) / 4
    return {"n": n, "hit1": h1 / n, "hit4": h4 / n, "mrr": mrr / n, "p4": p4 / n, "drug4": d4 / n}


def fmt(m):
    return "| " + " | ".join(f"{m[k]:.2f}" for k in ("hit1", "hit4", "mrr", "p4", "drug4")) + f" | {m['n']} |" if m else "| - | - | - | - | - | 0 |"


def table(title, rows, conditions, split=None):
    print(f"\n{title}\n\n| condition | Hit@1 | Hit@4 | MRR | Precision@4 | Drug hit@4 | n |\n| --- | --- | --- | --- | --- | --- | --- |")
    for c in conditions:
        sel = [r for r in rows if r["condition"] == c and r["type"] != "out_of_corpus" and (split is None or r["split"] == split)]
        print(f"| {c} {fmt(metrics(sel))}")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted((ROOT / "eval" / "retrieval" / "runs").glob("*.json"))[-1]
    run = json.loads(path.read_text(encoding="utf-8"))
    rows = run["rows"]
    split = {q["query"]: q["split"] for q in csv_rows()}
    for r in rows:
        r["split"] = split.get(r["query"], "dev")
    print(f"# Retrieval evaluation: {path.name}  ({len({r['qid'] for r in rows})} queries, {len(rows)} searches, saved {run.get('saved', '?')})")
    print(f"Collections at run time: {run.get('collections')}")
    table("## Drug queries (31): chunking A vs B, with and without the drug filter", [r for r in rows if r["type"] not in ("lab",)], CONDITIONS[:4])
    table("## Lab queries (9)", [r for r in rows if r["type"] == "lab"], CONDITIONS[4:])
    for sp in ("dev", "test"):
        table(f"## Drug queries, {sp} half only", [r for r in rows if r["type"] != "lab"], CONDITIONS[:4], split=sp)
    print("\n## By query type (Hit@4 / MRR)\n")
    types = sorted({r["type"] for r in rows if r["type"] not in ("out_of_corpus", "lab")})
    print("| type | " + " | ".join(CONDITIONS[:4]) + " |\n| --- | " + " | ".join("---" for _ in CONDITIONS[:4]) + " |")
    for t in types:
        cells = []
        for c in CONDITIONS[:4]:
            m = metrics([r for r in rows if r["type"] == t and r["condition"] == c])
            cells.append(f"{m['hit4']:.2f} / {m['mrr']:.2f} (n={m['n']})" if m else "-")
        print(f"| {t} | " + " | ".join(cells) + " |")
    print("\n## Out-of-corpus queries: top-1 similarity score of the raw search, against queries that have an answer\n")
    for c in ("B raw", "lab raw"):
        ins = [r["hits"][0]["score"] for r in rows if r["condition"] == c and r["type"] != "out_of_corpus" and r["hits"]]
        out = [r["hits"][0]["score"] for r in rows if r["condition"] == c and r["type"] == "out_of_corpus" and r["hits"]]
        if ins and out:
            print(f"- {c}: with an answer min {min(ins):.3f} / mean {sum(ins) / len(ins):.3f}; out of corpus max {max(out):.3f} / mean {sum(out) / len(out):.3f}")
    print("\n## Queries where the system (B filtered / lab filtered) has no correct chunk in the top 4\n")
    for r in rows:
        if r["condition"] in ("B filtered", "lab filtered") and r["type"] != "out_of_corpus" and not any(correct(h, r) for h in r["hits"][:4]):
            top = r["hits"][0] if r["hits"] else None
            print(f"- {r['qid']} [{r['type']}] {r['query']!r}: wanted {r['correct']} / {r['section']}; got {top and (top['drug'], top['section'])}")


def csv_rows():
    import csv
    with open(ROOT / "test_set" / "queries.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    main()
