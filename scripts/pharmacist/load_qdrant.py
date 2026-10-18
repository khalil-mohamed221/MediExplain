import json
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct

client = QdrantClient("localhost", port=6333)

SECTION_DIR = Path("data/chunks_sections")

point_id = 1

for file_path in SECTION_DIR.glob("*.json"):

    with open(file_path, encoding="utf-8") as f:
        chunks = json.load(f)

    points = []

    for chunk in chunks:

        # temporary placeholder vector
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

    print(f"Loaded {file_path.name}")

print("Done!")