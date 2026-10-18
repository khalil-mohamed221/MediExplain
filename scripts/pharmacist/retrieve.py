import json
from pathlib import Path

PROCESSED_DIR = Path("data/drugs_processed")


def get_drug(drug_name: str):
    drug_name = drug_name.lower()

    file_path = PROCESSED_DIR / f"{drug_name}.json"

    if not file_path.exists():
        return None

    with open(file_path, encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    drug = get_drug("ibuprofen")

    print(json.dumps(drug, indent=2))
