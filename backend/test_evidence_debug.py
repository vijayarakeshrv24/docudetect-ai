
from app.services.vector_store import collection

test_sources = [
    {
        "source_id": 2,
        "document_id": "1bbb9f68-91c3-4bd5-b22d-5b29e9965077",
        "chunk_id": 37
    },
    {
        "source_id": 10,
        "document_id": "b53794c5-9e97-47b8-aecc-e2391da31b70",
        "chunk_id": 46
    },
    {
        "source_id": 11,
        "document_id": "b53794c5-9e97-47b8-aecc-e2391da31b70",
        "chunk_id": 47
    },
    {
        "source_id": 19,
        "document_id": "ffe34c21-8ff9-41dc-83c3-a9f38d2105ee",
        "chunk_id": 52
    },
    {
        "source_id": 20,
        "document_id": "ffe34c21-8ff9-41dc-83c3-a9f38d2105ee",
        "chunk_id": 53
    }
]

print("\n========== EVIDENCE DEBUG ==========\n")

for source in test_sources:

    chunk_key = (
        f"{source['document_id']}_"
        f"{source['chunk_id']}"
    )

    result = collection.get(
        ids=[chunk_key],
        include=["documents", "metadatas"]
    )

    print("=" * 70)
    print(f"Source ID: {source['source_id']}")
    print(f"Chunk ID: {source['chunk_id']}")

    if not result["ids"]:
        print("ERROR: Chunk not found")
        continue

    metadata = result["metadatas"][0]
    evidence = result["documents"][0]

    print(f"Document: {metadata['filename']}")
    print(f"Page: {metadata['page_number']}")

    print("\nACTUAL EVIDENCE:\n")
    print(evidence)
    print("\n" + "=" * 70)

print("\nEVIDENCE DEBUG COMPLETED")
