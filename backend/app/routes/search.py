
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.embedding_service import generate_embeddings
from app.services.vector_store import search_chunks

router = APIRouter(
    prefix="/api/search",
    tags=["Semantic Search"]
)


class SearchRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


@router.post("/query")
def search_documents(request: SearchRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    # Convert the question into an embedding
    question_embedding = generate_embeddings([question])[0]

    # Retrieve relevant chunks from ChromaDB
    results = search_chunks(
        question_embedding,
        request.top_k
    )

    if not results:
        return {
            "message": "No documents found. Please upload a PDF first.",
            "question": question,
            "total_results": 0,
            "results": []
        }

    return {
        "message": "Semantic search completed successfully",
        "question": question,
        "total_results": len(results),
        "results": results
    }
