"""Cut the processed labels into chunks, two ways (Person 3, step 3).

Strategy A (drugs_fixed):    the 7 kept sections of a label joined into one text, cut every 1,500
                             characters with 200 overlap. A chunk may span two sections: `sections`
                             lists all of them, `section` is the one it starts in.
Strategy B (drugs_sections): one chunk per section; a section longer than 1,500 characters is cut with
                             the same splitter. Each chunk starts with "Drug: <name> | Section: <name>".

Splitter: the labels are one line of text after cleaning, so "recursive" means sentence boundaries
first, then words, never mid-word. Overlap = whole trailing sentences up to 200 characters.

Usage:  python scripts/pharmacist/chunking.py
Output: data/chunks/drugs_fixed.jsonl, data/chunks/drugs_sections.jsonl   (one chunk per line:
        {"id", "text", "metadata": {drug_generic, brand_names, section, sections, set_id, effective_time, url, strategy}})
"""
import json
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "drugs_processed"
OUT = ROOT / "data" / "chunks"
SIZE, OVERLAP = 1500, 200
TITLES = {
    "indications_and_usage": "Indications and usage", "dosage_and_administration": "Dosage and administration",
    "contraindications": "Contraindications", "warnings_and_cautions": "Warnings and cautions",
    "adverse_reactions": "Adverse reactions", "drug_interactions": "Drug interactions",
    "information_for_patients": "Information for patients",
}
NS = uuid.UUID("6f1d3c2e-8a4b-4c55-9b1e-0d2f6a7c9e10")   # fixed: same chunk -> same Qdrant point id


def pieces(text):
    """Sentences; a sentence longer than SIZE is cut into word groups."""
    out = []
    for s in re.split(r"(?<=[.!?;•])\s+", text):
        while len(s) > SIZE:
            cut = s.rfind(" ", 0, SIZE)
            cut = cut if cut > 0 else SIZE
            out.append(s[:cut])
            s = s[cut:].lstrip()
        if s:
            out.append(s)
    return out


def split(text):
    chunks, cur = [], []
    for p in pieces(text):
        if cur and len(" ".join(cur + [p])) > SIZE:
            chunks.append(" ".join(cur))
            keep = []                                   # overlap: trailing sentences, at most OVERLAP chars
            for s in reversed(cur):
                if len(" ".join([s] + keep)) > OVERLAP:
                    break
                keep.insert(0, s)
            while keep and len(" ".join(keep + [p])) > SIZE:
                keep.pop(0)
            cur = keep
        cur.append(p)
    if cur:
        chunks.append(" ".join(cur))
    return chunks


def meta(d, strategy, section, sections):
    return {"drug_generic": d["drug_generic"], "brand_names": "|".join(d["brand_names"]), "section": section,
            "sections": sections, "set_id": d["set_id"], "effective_time": d["effective_time"],
            "url": d["url"], "strategy": strategy}


def strategy_a(d):
    spans, text = [], ""
    for sec, body in d["sections"].items():
        if body:
            start = len(text)
            text += f"{TITLES[sec].upper()}: {body} "
            spans.append((start, len(text), sec))
    rows, pos = [], 0
    for c in split(text.strip()):
        start = text.find(c[:80], max(0, pos - OVERLAP - 50))
        start = start if start >= 0 else pos
        end, pos = start + len(c), start + len(c)
        secs = [s for a, b, s in spans if a < end and b > start]
        rows.append({"text": c, "metadata": meta(d, "A", secs[0], secs)})
    return rows


def strategy_b(d):
    rows = []
    name = d["drug_generic"].capitalize()
    for sec, body in d["sections"].items():
        for c in split(body) if body else []:
            rows.append({"text": f"Drug: {name} | Section: {TITLES[sec]}\n{c}", "metadata": meta(d, "B", sec, [sec])})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, fn in (("drugs_fixed", strategy_a), ("drugs_sections", strategy_b)):
        rows = []
        for p in sorted(PROCESSED.glob("*.json")):
            rows += fn(json.loads(p.read_text(encoding="utf-8")))
        for i, r in enumerate(rows):   # labels share boilerplate text, so the drug and position are part of the id
            r["id"] = str(uuid.uuid5(NS, f"{name}\n{r['metadata']['drug_generic']}\n{i}\n{r['text']}"))
        with open(OUT / f"{name}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps({"id": r["id"], "text": r["text"], "metadata": r["metadata"]}, ensure_ascii=False) + "\n")
        lens = [len(r["text"]) for r in rows]
        counts[name] = len(rows)
        print(f"{name:15} {len(rows):5} chunks, length min {min(lens)} / avg {sum(lens)//len(lens)} / max {max(lens)}")
    (OUT / "counts.json").write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
