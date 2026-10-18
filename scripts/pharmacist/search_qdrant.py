client.scroll(
    collection_name="drugs_sections",
    scroll_filter={
        "must": [
            {
                "key": "drug",
                "match": {
                    "value": "ibuprofen"
                }
            }
        ]
    },
    limit=10
)