
from app.services.embedding_service import (
    generate_embeddings
)

from app.services.vector_store import (
    hybrid_search,
    get_neighboring_chunks
)

from app.services.reranking_service import (
    rerank_chunks
)

from app.services.context_manager import (
    select_context_chunks
)

question = (
    "Compare the technology stacks "
    "of all three projects."
)

document_ids = [
    "1bbb9f68-91c3-4bd5-b22d-5b29e9965077",
    "b53794c5-9e97-47b8-aecc-e2391da31b70",
    "ffe34c21-8ff9-41dc-83c3-a9f38d2105ee"
]

embedding = generate_embeddings([question])[0]

expanded = {}

for document_id in document_ids:

    candidates = hybrid_search(
        question,
        embedding,
        top_k=10,
        document_ids=[document_id]
    )

    seeds = rerank_chunks(
        question,
        candidates,
        top_k=3
    )

    for seed in seeds:

        for chunk in [
            seed,
            *get_neighboring_chunks(seed, window=2)
        ]:

            metadata = chunk["metadata"]

            key = (
                metadata["document_id"],
                metadata["chunk_id"]
            )

            expanded[key] = chunk

ranked = rerank_chunks(
    question,
    list(expanded.values()),
    top_k=len(expanded)
)

result = select_context_chunks(
    ranked,
    token_budget=4400,
    required_document_ids=document_ids
)

stats = result["stats"]

print("\nCONTEXT MANAGER TEST")
print("=" * 60)

for key, value in stats.items():
    print(f"{key}: {value}")

assert result["chunks"], "No chunks selected"

assert (
    stats["estimated_context_tokens"] <= 4400
), "Token budget exceeded"

assert (
    stats["covered_documents"] == 3
), "Document coverage failed"

assert not stats["missing_document_ids"]

assert all(
    chunk["metadata"]["document_id"] in document_ids
    for chunk in result["chunks"]
), "Unexpected document selected"

print("\nContext manager test passed!")
