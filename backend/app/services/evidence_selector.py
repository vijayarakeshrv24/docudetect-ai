
import re

import numpy as np

from app.services.embedding_service import (
    generate_embeddings
)


# ==========================================
# CONFIGURATION
# ==========================================

WINDOW_SIZES = (12, 24, 48)
TOP_K = 3


# ==========================================
# STEP 1: GENERATE EVIDENCE PASSAGES
# ==========================================

def generate_evidence_passages(evidence):

    if not evidence or not evidence.strip():
        return []

    passages = []

    # Normalize whitespace without changing words

    normalized = " ".join(evidence.split())

    # Include individual lines

    for line in evidence.splitlines():

        line = line.strip()

        if len(line.split()) >= 4:
            passages.append(line)

    # Include sentence-level passages

    sentences = re.split(
        r"(?<=[.!?])\s+",
        normalized
    )

    for sentence in sentences:

        if len(sentence.split()) >= 4:
            passages.append(sentence)

    # Generate overlapping word windows

    words = normalized.split()

    for window_size in WINDOW_SIZES:

        stride = max(1, window_size // 4)

        for start in range(
            0,
            len(words),
            stride
        ):

            window = words[
                start:start + window_size
            ]

            if len(window) < 4:
                continue

            passages.append(
                " ".join(window)
            )

            if start + window_size >= len(words):
                break

    # Preserve complete evidence

    passages.append(normalized)

    # Remove duplicate passages

    return list(dict.fromkeys(passages))


# ==========================================
# STEP 2: RANK EVIDENCE PASSAGES
# ==========================================

def select_evidence(
    claim,
    evidence,
    top_k=TOP_K
):

    if top_k < 1:
        raise ValueError(
            "top_k must be at least 1."
        )

    passages = generate_evidence_passages(
        evidence
    )

    if not passages:
        return []

    # Batch embedding generation

    embeddings = np.asarray(
        generate_embeddings(
            [claim] + passages
        ),
        dtype=np.float32
    )

    claim_vector = embeddings[0]

    passage_vectors = embeddings[1:]

    # Calculate cosine similarity

    claim_norm = np.linalg.norm(
        claim_vector
    )

    passage_norms = np.linalg.norm(
        passage_vectors,
        axis=1
    )

    denominators = (
        claim_norm * passage_norms
    )

    similarities = np.divide(
        passage_vectors @ claim_vector,
        denominators,
        out=np.zeros(
            len(passages),
            dtype=np.float32
        ),
        where=denominators != 0
    )

    # Rank passages

    ranked_indices = np.argsort(
        -similarities,
        kind="stable"
    )

    results = []

    for index in ranked_indices[:top_k]:

        results.append({
            "evidence": passages[index],
            "relevance_score": round(
                float(similarities[index]),
                4
            ),
            "word_count": len(
                passages[index].split()
            )
        })

    return results
