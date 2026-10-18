import json
from pathlib import Path

PROCESSED_DIR = Path("data/drugs_processed")


def load_drug(drug_name: str):
    file_path = PROCESSED_DIR / f"{drug_name.lower()}.json"

    if not file_path.exists():
        return None

    with open(file_path, encoding="utf-8") as f:
        return json.load(f)


def explain_drug(drug_input):
    name = drug_input["name"]

    drug = load_drug(name)

    if drug is None:
        return {
            "name_on_doc": name,
            "generic": name.lower(),
            "as_prescribed": "",
            "purpose": "",
            "how_to_take": "",
            "common_side_effects": [],
            "warnings": [],
            "found_in_db": False,
            "sources": []
        }

    prescribed = (
        f"{drug_input.get('dose', '')} "
        f"{drug_input.get('frequency', '')} "
        f"for {drug_input.get('duration', '')}"
    ).strip()

    return {
        "name_on_doc": name,
        "generic": drug["drug"],
        "as_prescribed": prescribed,
        "purpose": drug["purpose"],
        "how_to_take": drug["dosage"],
        "common_side_effects": (
            [drug["side_effects"]]
            if drug["side_effects"]
            else []
        ),
        "warnings": (
            [drug["warnings"]]
            if drug["warnings"]
            else []
        ),
        "found_in_db": True,
        "sources": ["openFDA"]
    }


def run_pharmacist(input_data):
    results = []

    for drug in input_data["drugs"]:
        results.append(explain_drug(drug))

    return {
        "drugs": results,
        "interactions": []
    }


if __name__ == "__main__":

    sample_input = {
        "drugs": [
            {
                "name": "ibuprofen",
                "strength": "200 mg",
                "dose": "1 tablet",
                "frequency": "every 6 hours",
                "duration": "5 days"
            }
        ]
    }

    result = run_pharmacist(sample_input)

    print(json.dumps(result, indent=2))