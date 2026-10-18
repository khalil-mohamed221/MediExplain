import json
from pathlib import Path

RAW_DIR = Path("data/drugs_raw")
PROCESSED_DIR = Path("data/drugs_processed")

PROCESSED_DIR.mkdir(exist_ok=True)


def get_field(record, field_name):
    value = record.get(field_name, [])

    if isinstance(value, list):
        return " ".join(value)

    return str(value)


for file_path in RAW_DIR.glob("*.json"):

    print(f"Processing {file_path.name}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not data.get("results"):
        continue

    drug = data["results"][0]

    clean_record = {
        "drug": file_path.stem,
        "purpose": get_field(drug, "purpose"),
        "usage": get_field(drug, "indications_and_usage"),
        "dosage": get_field(drug, "dosage_and_administration"),
        "warnings": get_field(drug, "warnings"),
        "side_effects": get_field(drug, "adverse_reactions")
    }

    output_file = PROCESSED_DIR / file_path.name

    with open(output_file, "w", encoding="utf-8") as out:
        json.dump(clean_record, out, indent=2)

    print(f"Saved {output_file}")

print("Done!")