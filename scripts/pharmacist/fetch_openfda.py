"""Download one openFDA label per drug in data/drug_list.csv (Person 3, step 1 of the drug corpus).

Query = EXACT generic name (a plain search for metformin returns a sitagliptin + metformin
combination first), newest first, in this order: prescription oral, over-the-counter oral,
prescription any route, over-the-counter any route (inhalers, nasal sprays, insulin).
Also saves the most common brand names of that generic (for data/brand_to_generic.csv).

Usage:  python scripts/pharmacist/fetch_openfda.py          (only missing drugs)
        python scripts/pharmacist/fetch_openfda.py --force  (everything again)
Output: data/drugs_raw/<drug_key with _>.json  =  {"query": url, "label": {...}, "brands": [[name, count], ...]}
Optional: OPENFDA_API_KEY (environment or .env) raises the daily limit.
"""
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "drugs_raw"
API = "https://api.fda.gov/drug/label.json"
PEDIATRIC = re.compile(r"child|infant|pediatric|junior|kids", re.I)

def env(name):
    """Environment variable, else the line NAME=... in the repo's .env."""
    if os.environ.get(name):
        return os.environ[name]
    dotenv = ROOT / ".env"
    for line in dotenv.read_text(encoding="utf-8").splitlines() if dotenv.exists() else []:
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()
    return ""


KEY = env("OPENFDA_API_KEY")


def get(params):
    url = API + "?" + "&".join(f"{k}={v}" for k, v in params.items()) + (f"&api_key={KEY}" if KEY else "")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r), url
        except urllib.error.HTTPError as e:
            if e.code == 404:              # openFDA answers 404 for "no match"
                return None, url
            if (e.code != 429 and e.code < 500) or attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def slug(key):
    return key.replace(" ", "_")


def fetch(key):
    exact = quote(f'openfda.generic_name.exact:"{key.upper()}"', safe=':"')
    label, used = None, None
    # Oral first: "prescription first" alone returns the IV label for acetaminophen and pantoprazole.
    rx, otc, oral = ('+AND+openfda.product_type:"HUMAN+PRESCRIPTION+DRUG"', '+AND+openfda.product_type:"HUMAN+OTC+DRUG"',
                     '+AND+openfda.route:"ORAL"')
    for extra in (rx + oral, otc + oral, rx, otc):
        data, url = get({"search": exact + extra, "sort": "effective_time:desc", "limit": 10})
        time.sleep(0.3)
        # Skip children's products: the newest OTC acetaminophen label is a children's liquid.
        adult = [r for r in (data or {}).get("results", [])
                 if not PEDIATRIC.search(" ".join(r.get("openfda", {}).get("brand_name", []) + r.get("package_label_principal_display_panel", [])[:1]))]
        if adult:
            label, used = adult[0], url
            break
    if label is None:
        return None
    counts, _ = get({"search": exact, "count": "openfda.brand_name.exact", "limit": 15})
    time.sleep(0.3)
    brands = [[c["term"], c["count"]] for c in (counts or {}).get("results", [])]
    return {"query": used.replace(KEY, "<key>") if KEY else used, "label": label, "brands": brands}


def main():
    force = "--force" in sys.argv
    RAW.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "drug_list.csv", encoding="utf-8") as f:
        keys = [row["drug_generic"].strip() for row in csv.DictReader(f)]
    missing = []
    for key in keys:
        out = RAW / f"{slug(key)}.json"
        if out.exists() and not force:
            continue
        doc = fetch(key)
        if doc is None:
            missing.append(key)
            print(f"!! {key}: no label")
            continue
        out.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        o = doc["label"].get("openfda", {})
        print(f"ok {key:40} {o.get('product_type', ['?'])[0]:24} {doc['label'].get('effective_time')}  generic={o.get('generic_name')}")
    if missing:
        sys.exit(f"{len(missing)} drug(s) without a label: {missing}")


if __name__ == "__main__":
    main()
