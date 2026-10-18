import json
from pathlib import Path

PROCESSED_DIR = Path("data/drugs_processed")

FIXED_DIR = Path("data/chunks_fixed")
SECTION_DIR = Path("data/chunks_sections")

FIXED_DIR.mkdir(exist_ok=True)
SECTION_DIR.mkdir(exist_ok=True)

CHUNK_SIZE = 1500
OVERLAP = 200


def make_fixed_chunks(text):
    chunks = []

    start = 0

    while start < len(text):
        end = start + CHUNK_SIZE

        chunks.append(text[start:end])

        start += CHUNK_SIZE - OVERLAP

    return chunks


for file_path in PROCESSED_DIR.glob("*.json"):

    with open(file_path, encoding="utf-8") as f:
        drug = json.load(f)

    name = drug["drug"]

    # ---------------------
    # Fixed chunks
    # ---------------------

    combined_text = f"""
Purpose:
{drug['purpose']}

Usage:
{drug['usage']}

Dosage:
{drug['dosage']}

Warnings:
{drug['warnings']}

Side effects:
{drug['side_effects']}
"""

    fixed_chunks = make_fixed_chunks(combined_text)

    with open(
        FIXED_DIR / f"{name}.json",
        "w",
        encoding="utf-8"
    ) as out:
        json.dump(fixed_chunks, out, indent=2)

    # ---------------------
    # Section chunks
    # ---------------------

    sections = []

    for section in [
        "purpose",
        "usage",
        "dosage",
        "warnings",
        "side_effects"
    ]:

        sections.append({
            "drug": name,
            "section": section,
            "text": drug.get(section, "")
        })

    with open(
        SECTION_DIR / f"{name}.json",
        "w",
        encoding="utf-8"
    ) as out:
        json.dump(sections, out, indent=2)

print("Chunk generation completed.")