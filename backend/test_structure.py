
from app.services.vector_store import get_document_structure

document_id = "b53794c5-9e97-47b8-aecc-e2391da31b70"

results = get_document_structure(document_id)

print("\nDOCUMENT STRUCTURE SEARCH")
print("=" * 60)

print("Total matching chunks:", len(results))

for chunk in results:
    metadata = chunk["metadata"]

    print("\nPage:", metadata["page_number"])
    print("Chunk:", metadata["chunk_id"])
    print("-" * 60)
    print(chunk["text"])
