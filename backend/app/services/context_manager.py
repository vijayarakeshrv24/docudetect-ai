
import tiktoken

# Tokenizer used for approximate token counting
tokenizer = tiktoken.get_encoding("o200k_base")

DEFAULT_CONTEXT_BUDGET = 4400


def estimate_tokens(text):
    """
    Estimate the number of tokens in a text.
    """

    return len(
        tokenizer.encode(
            text,
            disallowed_special=()
        )
    )


def chunk_key(chunk):
    metadata = chunk["metadata"]

    return (
        metadata["document_id"],
        metadata["chunk_id"]
    )


def format_chunk(chunk, source_id):
    """
    Format a chunk exactly as it will appear
    in the LLM context.
    """

    metadata = chunk["metadata"]

    return (
        f"[Source {source_id}]\n"
        f"Document: {metadata['filename']}\n"
        f"Page: {metadata['page_number']}\n"
        f"Chunk ID: {metadata['chunk_id']}\n\n"
        f"Content:\n{chunk['text']}"
    )


def select_context_chunks(
    chunks,
    token_budget=DEFAULT_CONTEXT_BUDGET,
    required_document_ids=None
):
    """
    Select relevant chunks within a token budget.

    Preserve document coverage where possible.
    """

    required_document_ids = (
        required_document_ids or []
    )

    # Remove duplicate chunks
    unique_chunks = {}

    for chunk in chunks:

        key = chunk_key(chunk)

        if key not in unique_chunks:
            unique_chunks[key] = chunk

        elif chunk.get(
            "rerank_score", float("-inf")
        ) > unique_chunks[key].get(
            "rerank_score", float("-inf")
        ):
            unique_chunks[key] = chunk

    candidates = list(unique_chunks.values())

    # Prioritize chunks using reranking scores
    ranked_chunks = sorted(
        candidates,
        key=lambda chunk: chunk.get(
            "rerank_score",
            float("-inf")
        ),
        reverse=True
    )

    selected_chunks = []
    selected_keys = set()

    def build_context(items):

        ordered = sorted(
            items,
            key=chunk_key
        )

        return "\n\n".join(
            format_chunk(chunk, index)
            for index, chunk in enumerate(
                ordered, start=1
            )
        )

    def add_chunk(chunk):

        key = chunk_key(chunk)

        if key in selected_keys:
            return False

        proposed_chunks = (
            selected_chunks + [chunk]
        )

        proposed_context = build_context(
            proposed_chunks
        )

        proposed_tokens = estimate_tokens(
            proposed_context
        )

        if proposed_tokens > token_budget:
            return False

        selected_chunks.append(chunk)
        selected_keys.add(key)

        return True

    # Phase 1: Preserve document coverage
    for document_id in required_document_ids:

        document_chunks = [
            chunk
            for chunk in ranked_chunks
            if chunk["metadata"]["document_id"]
            == document_id
        ]

        for chunk in document_chunks:

            if add_chunk(chunk):
                break

    # Phase 2: Fill remaining budget using relevance
    for chunk in ranked_chunks:
        add_chunk(chunk)

    # Restore original document ordering
    selected_chunks.sort(key=chunk_key)

    final_context = build_context(
        selected_chunks
    )

    covered_document_ids = sorted({
        chunk["metadata"]["document_id"]
        for chunk in selected_chunks
    })

    missing_document_ids = [
        document_id
        for document_id in required_document_ids
        if document_id not in covered_document_ids
    ]

    return {
        "chunks": selected_chunks,
        "stats": {
            "candidate_chunks": len(candidates),
            "selected_chunks": len(selected_chunks),
            "excluded_chunks": (
                len(candidates) -
                len(selected_chunks)
            ),
            "estimated_original_tokens": (
                estimate_tokens(
                    build_context(candidates)
                )
            ),
            "estimated_context_tokens": (
                estimate_tokens(final_context)
            ),
            "context_token_budget": token_budget,
            "covered_documents": len(
                covered_document_ids
            ),
            "covered_document_ids": (
                covered_document_ids
            ),
            "missing_document_ids": (
                missing_document_ids
            )
        }
    }
