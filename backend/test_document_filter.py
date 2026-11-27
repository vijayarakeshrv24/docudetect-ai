
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import hybrid_search

question = "Explain the technologies used in this project"

document_ids = [
    "1bbb9f68-91c3-4bd5-b22d-5b29e9965077"
]

question_embedding = generate_embeddings([question])[0]

results = hybrid_search(
    question,
    question_embedding,
    top_k=5,
    document_ids=document_ids
)

print("\nDOCUMENT FILTER TEST")
print("=" * 60)

for index, chunk in enumerate(results, start=1):

    metadata = chunk["metadata"]

    print(f"\nResult {index}")
    print("Filename:", metadata["filename"])
    print("Document ID:", metadata["document_id"])
    print("Page:", metadata["page_number"])
    print("Score:", chunk["score"])
    print("Content:", chunk["text"][:300])

assert results, "No results retrieved"

assert all(
    chunk["metadata"]["document_id"] in document_ids
    for chunk in results
), "Document filtering failed"

print("\nDocument filtering test passed!")
