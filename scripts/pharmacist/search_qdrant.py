from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

client = QdrantClient("localhost", port=6333)

drug_name = "ibuprofen"

results, _ = client.scroll(
    collection_name="drugs_sections",
    scroll_filter=Filter(
        must=[
            FieldCondition(
                key="drug",
                match=MatchValue(value=drug_name)
            )
        ]
    ),
    limit=20
)

for item in results:
    print(item.payload)