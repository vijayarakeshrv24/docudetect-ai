
from sentence_transformers import CrossEncoder

# Load a lightweight reranking model
reranker = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


def rerank_chunks(question, chunks, top_k=5):
    """
    Reorder retrieved chunks based on
    their relevance to the question.
    """

    if not chunks:
        return []

    pairs = [
        (question, chunk["text"])
        for chunk in chunks
    ]

    scores = reranker.predict(pairs)

    ranked_chunks = []

    for chunk, score in zip(chunks, scores):
        ranked_chunks.append({
            **chunk,
            "rerank_score": float(score)
        })

    ranked_chunks.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return ranked_chunks[:top_k]
