"""Build the lab knowledge base: MedlinePlus lab-test pages -> one record per (test, section).

Owner: Person 4.
Usage (repo root):  python scripts/lab/build_lab_corpus.py
Reads data/lab_tests.csv (one row per test key + its MedlinePlus page), downloads each page once
into data/corpus/medlineplus_html/ (not committed), and writes data/corpus/lab_guides.jsonl.
Same logic as workflows/code/ING_Lab_split.js, which does this inside n8n.

Sections (data/README.md, "Lab section"): used_for, why_needed, results_meaning, other_info.
"What is …?" is merged into used_for: it defines the substance, which the explanation needs.
Pages shared by several tests (RBC indices, cholesterol, bilirubin, PT/INR, vitamin B) are
stored once per test key, so the Qdrant filter on metadata.test_name always finds them.
"""
import csv, html, json, re, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CACHE = ROOT / "data" / "corpus" / "medlineplus_html"
OUT = ROOT / "data" / "corpus" / "lab_guides.jsonl"

KEEP = [  # specific patterns before the generic "what is"
    (r"^what (is|are) (it|they) used for", "used_for"),
    (r"^why do i need", "why_needed"),
    (r"^what do the results mean", "results_meaning"),
    (r"^is there anything else i (need to|should) know", "other_info"),
    (r"^what (is|are) ", "what_is"),
]


def clean(fragment):
    text = re.sub(r"<li[^>]*>", "\n- ", fragment)
    text = re.sub(r"</p>|<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace("�", " ").replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def section_key(heading):
    h = heading.lower()
    return next((key for pattern, key in KEEP if re.search(pattern, h)), None)


def fetch(url):
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / ".gitignore").write_text("*\n")  # downloaded pages stay local
    path =CACHE / (url.rstrip("/").rsplit("/", 1)[-1] + ".html")
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "MediExplain student project"})
        path.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        time.sleep(1)  # be polite to MedlinePlus
    return path.read_text(encoding="utf-8", errors="replace")


def split_page(raw, test, url):
    title = clean(re.search(r"<h1[^>]*>(.*?)</h1>", raw, re.S).group(1))
    found = {}
    for m in re.finditer(r'<div class="mp-content">\s*<h2>(.*?)</h2>(.*?)</div>\s*</section>', raw, re.S):
        heading = clean(m.group(1))
        key = section_key(heading)
        if key:
            found[key] = (heading, clean(m.group(2)))
    if "what_is" in found and "used_for" in found:
        what_body = re.sub(r"\n?Other names?:.*", "", found.pop("what_is")[1], flags=re.S).strip()
        heading, body = found["used_for"]
        found["used_for"] = (heading, what_body + "\n" + body)
    found.pop("what_is", None)
    return [{
        "test_name": test, "section": key, "heading": heading, "page_title": title, "url": url,
        "text": f"Test: {title} | Section: {heading}\n{body}",
    } for key, (heading, body) in found.items()]


def main():
    tests = list(csv.DictReader(open(ROOT / "data" / "lab_tests.csv", encoding="utf-8-sig")))
    records = []
    for t in tests:
        url = t["medlineplus_url"].strip()
        recs = split_page(fetch(url), t["test"], url)
        if not recs:
            raise SystemExit(f"no sections found for {t['test']} ({url}) - page layout changed?")
        records += recs
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    sizes = sorted(len(r["text"]) for r in records)
    pages = len({r["url"] for r in records})
    print(f"{len(records)} records, {len(tests)} tests, {pages} pages; "
          f"chars min/median/max {sizes[0]}/{sizes[len(sizes) // 2]}/{sizes[-1]}")


if __name__ == "__main__":
    main()
