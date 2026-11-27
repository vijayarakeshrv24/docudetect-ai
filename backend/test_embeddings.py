
from app.services.embedding_service import generate_embeddings

texts = [
    "What is artificial intelligence?",
    "Machine learning is a subset of AI."
]

vectors = generate_embeddings(texts)

print("Total embeddings:", len(vectors))
print("Vector dimensions:", len(vectors[0]))
print("First vector:", vectors[0][:5])
