from app.services.vector_store import keyword_search

query = """
JPlag plagiarism detection source code similarity
functional test cases generated from source files
test inputs expected outputs
"""

results = keyword_search(query, top_k=10)

for rank, chunk in enumerate(results, start=1):
    metadata = chunk["metadata"]

    print(
        f"Rank: {rank} | "
        f"Chunk: {metadata['chunk_id']} | "
        f"Page: {metadata['page_number']} | "
        f"Score: {chunk['keyword_score']:.4f}"
    )