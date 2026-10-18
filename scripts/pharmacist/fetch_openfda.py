import csv
import json
import requests
from pathlib import Path

DATA_DIR = Path("data")
RAW_DIR = DATA_DIR / "drugs_raw"

RAW_DIR.mkdir(exist_ok=True)

with open(DATA_DIR / "drug_list.csv", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        drug = row["drug_generic"].strip()

        print(f"Fetching {drug}...")

        url = (
            "https://api.fda.gov/drug/label.json"
            f"?search=openfda.generic_name:{drug}&limit=1"
        )

        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()

            data = response.json()

            output_file = RAW_DIR / f"{drug}.json"

            with open(output_file, "w", encoding="utf-8") as out:
                json.dump(data, out, indent=2)

            print(f"Saved {output_file}")

        except Exception as e:
            print(f"Failed for {drug}: {e}")