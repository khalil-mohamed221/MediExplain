import json
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue


client = QdrantClient("localhost", port=6333)

INTERACTIONS_FILE = Path("data/drug_interactions.json")

with open(INTERACTIONS_FILE, encoding="utf-8") as f:
    INTERACTIONS = json.load(f)


def load_from_qdrant(drug_name):

    results, _ = client.scroll(
        collection_name="drugs_sections",
        scroll_filter=Filter(
            must=[
                FieldCondition(
                    key="drug",
                    match=MatchValue(value=drug_name.lower())
                )
            ]
        ),
        limit=20
    )

    if not results:
        return None

    drug = {
        "drug": drug_name.lower(),
        "purpose": "",
        "usage": "",
        "dosage": "",
        "warnings": "",
        "side_effects": ""
    }

    for point in results:

        section = point.payload["section"]

        drug[section] = point.payload["text"]

    return drug


def explain_drug(drug_input):

    name = drug_input["name"]

    drug = load_from_qdrant(name)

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
        "sources": ["openFDA", "Qdrant"]
    }


def check_interactions(drugs):

    interactions = []

    names = [
        drug["name"].lower()
        for drug in drugs
    ]

    for i in range(len(names)):
        for j in range(i + 1, len(names)):

            key = f"{names[i]}|{names[j]}"

            if key in INTERACTIONS:

                interactions.append({
                    "drugs": [names[i], names[j]],
                    "note": INTERACTIONS[key],
                    "source": "drug_interactions.json"
                })

    return interactions


def run_pharmacist(input_data):

    results = []

    for drug in input_data["drugs"]:
        results.append(explain_drug(drug))

    return {
        "drugs": results,
        "interactions": check_interactions(
            input_data["drugs"]
        )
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
            },
            {
                "name": "aspirin",
                "strength": "81 mg",
                "dose": "1 tablet",
                "frequency": "daily",
                "duration": "30 days"
            }
        ]
    }

    result = run_pharmacist(sample_input)

    print(json.dumps(result, indent=2))