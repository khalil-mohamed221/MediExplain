from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient("localhost", port=6333)

for collection_name in [
    "drugs_fixed",
    "drugs_sections"
]:
    try:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=384,
                distance=Distance.COSINE,
            ),
        )

        print(f"Created {collection_name}")

    except Exception:
        print(f"{collection_name} already exists")
