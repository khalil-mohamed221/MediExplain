#!/usr/bin/env python3
"""Import lotussiem's test documents from the branch origin/p6-evaluation into our test set (Person 1 / P6, medo).

Their branch holds 20 synthetic documents as Markdown (10 prescriptions, 10 lab reports) with ground truth in their own layout.
It cannot be merged as it is (older base, other file names, ground truth that is not contract A), so this script reads the files
straight from the branch with `git show` and:

  1. keeps their Markdown, BOM removed, all 20 in test_set/documents/p6_source.md  (their words; headings pushed two levels down)
  2. renders each one as a PNG image with the same plain look as P2's documents -> test_set/documents/<ID>.png
     (the Reader needs a picture, and Playwright, which P2 used, is not needed)
  3. converts the ground truth to the shape of data/README.md section 4 (contract A + expected_route + expected_status)
     -> test_set/ground_truth/<ID>.json
  4. adds the documents to test_set/split.csv with their dev/test split

Ids: rx_001..010 -> RX-003..RX-012, lab_001..010 -> LAB-002..LAB-011 (RX-001, RX-002, LAB-001 are P2's). Re-running replaces
the same files. Run it from PowerShell (Git Bash cannot find git).

Usage:  python scripts/p6/import_testset.py
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "origin/p6-evaluation"
TS = ROOT / "test_set"


def show(path):
    r = subprocess.run(["git", "show", f"{BRANCH}:{path}"], cwd=ROOT, capture_output=True)
    if r.returncode:
        sys.exit(f"git show {BRANCH}:{path} failed: {r.stderr.decode(errors='replace')[:200]}")
    return r.stdout.decode("utf-8").lstrip("﻿")


def new_id(old):
    kind, n = old.split("_")
    return f"RX-{int(n) + 2:03d}" if kind == "rx" else f"LAB-{int(n) + 1:03d}"


# ---------------------------------------------------------------- lab names -> test keys (same rule as the Lab code)
def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def test_keys():
    out = {}
    with open(ROOT / "data" / "lab_tests.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            for a in [row["test"], *row["aliases"].split("|")]:
                if a.strip():
                    out[norm(a)] = row["test"]
    return out


def parse_range(txt):
    if not txt or str(txt).strip().lower() in ("none", "null", "n/a", ""):
        return None, None
    t = re.sub(r"\(.*?\)", "", str(txt)).strip()
    m = re.fullmatch(r"([\d.]+)\s*-\s*([\d.]+)", t)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.fullmatch(r"<\s*=?\s*([\d.]+)", t)
    if m:
        return None, float(m.group(1))
    m = re.fullmatch(r">\s*=?\s*([\d.]+)", t)
    if m:
        return float(m.group(1)), None
    return None, None


def number(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def strength(s):
    # As printed on the document ("10mg"): ground truth is what the paper says, so a Reader that copies it is right.
    # (The first conversion inserted a space - "10 mg" - and the scorer counted 15 correct readings as wrong; found 19 Oct.)
    return str(s).strip() if s else None


def convert(old_id, gt, keys):
    ident = new_id(old_id)
    if gt["type"] == "prescription":
        out = {"doc_type_guess": "prescription", "legibility": 1.0,
               "drugs": [{"name": d["name"], "strength": strength(d.get("dosage")), "dose": None,
                          "frequency": d.get("frequency"), "duration": None, "confidence": 1.0} for d in gt["drugs"]],
               "tests": [], "unreadable_fields": [], "expected_route": "prescription",
               "expected_interactions": [sorted(x["drugs"]) for x in gt.get("interactions", [])]}
        return ident, out, []
    tests, status, unknown = [], {}, []
    for t in gt["tests"]:
        lo, hi = parse_range(t.get("reference_range"))
        value = number(t["value"])
        flag = (t.get("flag") or "").strip().upper()
        tests.append({"name": t["name"], "value": value, "unit": t.get("unit"), "ref_low": lo, "ref_high": hi,
                      "printed_flag": {"HIGH": "H", "LOW": "L", "CRITICAL": "H" if (hi is not None and value is not None and value > hi) else "L"}.get(flag),
                      "confidence": 1.0})
        key = keys.get(norm(t["name"]))
        if not key:
            unknown.append(t["name"])
            continue
        if value is None:
            continue
        if flag == "CRITICAL":
            status[key] = "critical_high" if (hi is not None and value > hi) else "critical_low"
        else:
            status[key] = {"HIGH": "high", "LOW": "low", "NORMAL": "normal"}.get(flag, "normal")
    out = {"doc_type_guess": "lab_report", "legibility": 1.0, "drugs": [], "tests": tests, "unreadable_fields": [],
           "expected_route": "lab_report", "expected_status": status}
    return ident, out, unknown


# ---------------------------------------------------------------- render a Markdown document as a picture
def render(md, out_path, ref):
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        for name in (["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default(size)

    W, M = 1240, 56
    d0 = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    text_w = lambda s, f: d0.textlength(s, font=f)
    ops, y = [], 48                                   # ("text", x, y, str, font) / ("line", x1, y1, x2, y2) / ("rect", ...)

    def runs(line, size):                             # **bold** inline -> [(text, bold)]
        parts = re.split(r"\*\*", line)
        return [(p, i % 2 == 1) for i, p in enumerate(parts) if p]

    def put_runs(line, x, y, size, color="#111111"):
        for txt, b in runs(line, size):
            f = font(size, b)
            ops.append(("text", x, y, txt, f, color))
            x += text_w(txt, f)
        return x

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            y += 10
        elif ln.startswith("# "):
            ops.append(("text", M, y, ln[2:], font(34, True), "#1a3a5c")); y += 52
        elif ln.startswith("## "):
            ops.append(("text", M, y, ln[3:], font(26, True), "#1a3a5c")); y += 42
        elif ln.startswith("### "):
            ops.append(("text", M, y, ln[4:], font(21, True), "#1a3a5c")); y += 36
        elif ln.strip() == "---":
            ops.append(("line", M, y + 8, W - M, y + 8, "#a8b6c4")); y += 24
        elif ln.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                cells = [c.strip().strip("*") for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            n = len(rows[0])
            size = 19
            fr, fb = font(size), font(size, True)
            widths = [max(text_w(r[c] if c < len(r) else "", fb if k == 0 else fr) for k, r in enumerate(rows)) + 26 for c in range(n)]
            scale = (W - 2 * M) / sum(widths)
            widths = [w * scale if scale < 1 else w for w in widths]
            if scale < 1:
                size = max(13, int(size * scale)); fr, fb = font(size), font(size, True)
            rh = size + 20
            x0 = M
            for k, r in enumerate(rows):
                xx = x0
                for c in range(n):
                    ops.append(("rect", xx, y, xx + widths[c], y + rh, "#eef2f6" if k == 0 else None))
                    ops.append(("text", xx + 8, y + 9, r[c] if c < len(r) else "", fb if k == 0 else fr, "#111111"))
                    xx += widths[c]
                y += rh
            y += 10
        else:
            put_runs(ln, M, y, 20); y += 32
        i += 1
    y += 40
    ops.append(("line", M, y, W - M, y, "#e3e3e3"))
    ops.append(("text", M, y + 10, "SYNTHETIC DOCUMENT - generated for software testing. Not a real prescription or report.", font(13), "#999999"))
    ops.append(("text", W - M - 120, y + 10, ref, font(13), "#999999"))
    img = Image.new("RGB", (W, y + 50), "white")
    dr = ImageDraw.Draw(img)
    for op in ops:
        if op[0] == "text":
            dr.text((op[1], op[2]), op[3], font=op[4], fill=op[5])
        elif op[0] == "line":
            dr.line((op[1], op[2], op[3], op[4]), fill=op[5], width=2)
        else:
            if op[5]:
                dr.rectangle((op[1], op[2], op[3], op[4]), fill=op[5])
            dr.rectangle((op[1], op[2], op[3], op[4]), outline="#c3ccd5")
    img.save(out_path)


def main():
    keys = test_keys()
    sources = ["# lotussiem's 20 source documents (verbatim)\n\nWritten by lotussiem on branch `p6-evaluation` as Markdown (byte-order mark removed, nothing else changed). "
               "`scripts/p6/import_testset.py` renders each one as `RX-003…012.png` / `LAB-002…011.png`. Ids: `rx_N → RX-(N+2)`, `lab_N → LAB-(N+1)`.\n"]
    split_csv = TS / "split.csv"
    existing = list(csv.DictReader(open(split_csv, encoding="utf-8-sig", newline="")))
    rows = [r for r in existing if not re.fullmatch(r"(RX-(00[3-9]|01[0-2])|LAB-(00[2-9]|01[01]))", r["doc_id"])]
    branch_split = {r["document_id"]: r["set"] for r in csv.DictReader(show("test_set/split.csv").splitlines())}
    gaps = {}
    for kind in ("rx", "lab"):
        for n in range(1, 11):
            old = f"{kind}_{n:03d}"
            md = show(f"test_set/documents/{old}.md")
            gt = json.loads(show(f"test_set/ground_truth/{old}.json"))
            ident, out, unknown = convert(old, gt, keys)
            body = "\n".join(("##" + ln if re.match(r"#{1,4} ", ln) else ln) for ln in md.strip("\n").split("\n"))
            sources.append(f"## {old}  →  {ident}\n\n{body}")
            render(md, TS / "documents" / f"{ident}.png", ident)
            (TS / "ground_truth" / f"{ident}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
            rows.append({"doc_id": ident, "type": "prescription" if kind == "rx" else "lab_report", "split": branch_split[old]})
            if unknown:
                gaps[ident] = unknown
            print(f"{old} -> {ident}  ({branch_split[old]})")
    (TS / "documents" / "p6_source.md").write_text("\n\n".join(sources).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    with open(split_csv, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=["doc_id", "type", "split"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("\ntests whose printed name is not in data/lab_tests.csv (no expected_status for them):")
    for k, v in gaps.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
