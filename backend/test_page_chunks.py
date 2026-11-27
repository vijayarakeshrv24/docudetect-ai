
from app.services.vector_store import get_chunks_by_page

DOCUMENT_ID = "b53794c5-9e97-47b8-aecc-e2391da31b70"

chunks = get_chunks_by_page(
    DOCUMENT_ID,
    [28, 29]
)

for chunk in chunks:
    print("\n" + "=" * 70)

    print("Page:", chunk["page_number"])
    print("Chunk ID:", chunk["chunk_id"])
    print("Chunk Index:", chunk["chunk_index"])

    print("\nText:")
    print(chunk["text"])
