
from app.services.vector_store import get_neighboring_chunks

test_chunk = {
    "metadata": {
        "document_id": "b53794c5-9e97-47b8-aecc-e2391da31b70",
        "chunk_id": 63
    }
}

results = get_neighboring_chunks(
    test_chunk,
    window=1
)

for chunk in results:
    metadata = chunk["metadata"]

    print(
        f"\nChunk: {metadata['chunk_id']}"
        f"\nPage: {metadata['page_number']}"
        f"\nContent:\n{chunk['text'][:300]}"
    )

    print("-" * 60)
