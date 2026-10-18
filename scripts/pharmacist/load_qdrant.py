import json
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct

client = QdrantClient("localhost", port=6333)

SECTION_DIR = Path("data/chunks_sections")
FIXED_DIR = Path("data/chunks_fixed")

point_id = 1

# -------------------------
# Load section chunks
# -------------------------

for file_path in SECTION_DIR.glob("*.json"):

    with open(file_path, encoding="utf-8") as f:
        chunks = json.load(f)

    points = []

    for chunk in chunks:

        vector = [0.1] * 384

        points.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload=chunk
            )
        )

        point_id += 1

    client.upsert(
        collection_name="drugs_sections",
        points=points
    )

    print(f"Loaded SECTIONS: {file_path.name}")

# -------------------------
# Load fixed chunks
# -------------------------

for file_path in FIXED_DIR.glob("*.json"):

    with open(file_path, encoding="utf-8") as f:
        chunks = json.load(f)

    points = []

    for chunk in chunks:

        vector = [0.1] * 384

        points.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "drug": file_path.stem,
                    "text": chunk
                }
            )
        )

        point_id += 1

    client.upsert(
        collection_name="drugs_fixed",
        points=points
    )

    print(f"Loaded FIXED: {file_path.name}")

print("Done!")