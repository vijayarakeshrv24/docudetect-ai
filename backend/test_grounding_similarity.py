
import numpy as np

from app.services.embedding_service import (
    generate_embeddings
)


def cosine_similarity(vector_a, vector_b):

    a = np.asarray(vector_a)
    b = np.asarray(vector_b)

    denominator = (
        np.linalg.norm(a) *
        np.linalg.norm(b)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(a, b) / denominator
    )


evidence = (
    "The application uses MongoDB to store "
    "student assessment results."
)


test_cases = [
    {
        "claim": "MongoDB stores student assessment results.",
        "expected": "supported"
    },
    {
        "claim": "The application uses AES-256 encryption.",
        "expected": "insufficient_evidence"
    },
    {
        "claim": "The application does not use MongoDB.",
        "expected": "contradicted"
    },
    {
        "claim": "The application uses PostgreSQL instead of MongoDB.",
        "expected": "contradicted"
    },
    {
        "claim": "The application is deployed on AWS.",
        "expected": "insufficient_evidence"
    },
    {
        "claim": "Student evaluation results are stored in MongoDB.",
        "expected": "supported"
    },
    {
        "claim": "MongoDB encrypts assessment results using AES-256.",
        "expected": "insufficient_evidence"
    },
    {
        "claim": "The database stores student passwords.",
        "expected": "insufficient_evidence"
    },
    {
        "claim": "MongoDB is not used to store assessment results.",
        "expected": "contradicted"
    }
]


texts = [evidence] + [
    test["claim"]
    for test in test_cases
]

embeddings = generate_embeddings(texts)

evidence_embedding = embeddings[0]


print("\n========== EVIDENCE RELEVANCE TEST ==========\n")

print(f"Evidence: {evidence}\n")


for index, test in enumerate(test_cases, start=1):

    similarity = cosine_similarity(
        evidence_embedding,
        embeddings[index]
    )

    print(f"Test {index}")
    print(f"Claim: {test['claim']}")
    print(f"Expected: {test['expected']}")
    print(f"Similarity: {similarity:.4f}")
    print("-" * 60)


print("\nEvidence relevance test completed.")
