from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from groq import (
    RateLimitError,
    APITimeoutError,
    APIConnectionError
)
from app.services.vector_store import list_documents
from app.services.retrieval_service import retrieve_context, NoMatchingChunksError

from app.services.llm_services import generate_answer

from app.services.context_manager import (
    format_chunk
)

from app.services.citation_service import validate_citations

from app.services.grounding_service import (
    validate_grounding
)
router = APIRouter(
    prefix="/api/ask",
    tags=["RAG Question Answering"]
)


class AskRequest(BaseModel):

    question: str = Field(min_length=1)

    top_k: int = Field(
        default=5,
        ge=1,
        le=10
    )

    document_ids: list[str] | None = None


@router.post("/")
def ask_documents(request: AskRequest):

    # STEP 1: Validate the question

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    # STEP 2: Validate document selection

    available_ids = {
        document["document_id"]
        for document in list_documents()
    }

    if request.document_ids is not None:

        if not request.document_ids:
            raise HTTPException(
                status_code=400,
                detail="Select at least one document"
            )

        selected_ids = list(
            dict.fromkeys(request.document_ids)
        )

        invalid_ids = [
            document_id
            for document_id in selected_ids
            if document_id not in available_ids
        ]

        if invalid_ids:
            raise HTTPException(
                status_code=404,
                detail={
                    "message": "Document not found",
                    "document_ids": invalid_ids
                }
            )

    else:

        selected_ids = sorted(available_ids)

    if not selected_ids:
        raise HTTPException(
            status_code=404,
            detail=(
                "No documents found. "
                "Please upload a PDF first."
            )
        )

    # Retrieve evidence using the optimized production service.
    try:
        context_result = retrieve_context(
            question, selected_ids, top_k=request.top_k
        )
    except NoMatchingChunksError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    ordered_chunks = context_result["chunks"]

    context_stats = context_result["stats"]

    if not ordered_chunks:
        raise HTTPException(
            status_code=422,
            detail=(
                "No evidence fits within "
                "the context budget."
            )
        )

    if context_stats["missing_document_ids"]:

        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "Unable to include evidence from "
                    "every required document within "
                    "the context budget."
                ),
                "missing_document_ids": (
                    context_stats["missing_document_ids"]
                )
            }
        )

    # Context budget diagnostics

    print("\n========== CONTEXT BUDGET ==========")

    for key, value in context_stats.items():

        print(f"{key}: {value}")

    print("====================================\n")

    # STEP 11: Build context, metadata and evidence

    context_parts = []

    sources = []

    source_evidence = {}

    for index, chunk in enumerate(
        ordered_chunks,
        start=1
    ):

        metadata = chunk["metadata"]

        marker = f"[Source {index}]"

        # Store original evidence for grounding validation

        source_evidence[index] = chunk["text"]

        # Build LLM context

        context_parts.append(
            format_chunk(chunk, index)
        )

        sources.append({
            "source_id": index,
            "citation": marker,
            "filename": metadata["filename"],
            "page_number": metadata["page_number"],
            "document_id": metadata["document_id"],
            "chunk_id": metadata["chunk_id"]
        })

    context = "\n\n".join(context_parts)

    # STEP 12: Generate answer using Groq

    
    # STEP 12: Generate answer using Groq

    try:

        answer = generate_answer(
            question,
            context
        )

    except RateLimitError as error:

        print("Groq rate limit reached:", error)

        headers = {}

        retry_after = error.response.headers.get(
            "retry-after"
        )

        if retry_after:
            headers["Retry-After"] = retry_after

        raise HTTPException(
            status_code=429,
            detail=(
                "The AI service rate limit has been reached. "
                "Please try again later."
            ),
            headers=headers
        ) from error

    except APITimeoutError as error:

        print("Groq request timed out:", error)

        raise HTTPException(
            status_code=504,
            detail=(
                "The AI service took too long to respond. "
                "Please try again."
            )
        ) from error

    except APIConnectionError as error:

        print("Groq connection error:", error)

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to connect to the AI service. "
                "Please try again later."
            )
        ) from error

    except Exception as error:

        print("\n========== GROQ ERROR ==========")
        print(f"Error type: {type(error).__name__}")
        print(f"Error details: {error}")
        print("================================\n")

        raise HTTPException(
            status_code=502,
            detail="Unable to generate an answer."
        ) from error


    
    # STEP 13: Normalize and validate citations

    answer, cited_sources = validate_citations(
        answer,
        sources
    )

    # Attach original retrieved evidence
    # only to validated cited sources.

    cited_sources = [
        {
            **source,
            "evidence": source_evidence[
                source["source_id"]
            ]
        }
        for source in cited_sources
    ]

    # STEP 14: Grounding validation

    try:

        grounding_report = validate_grounding(
            answer,
            source_evidence
        )

        print("\n========== GROUNDING REPORT ==========")

        print(
            "Status:",
            grounding_report["status"]
        )

        print(
            "Total claims:",
            grounding_report["total_claims"]
        )

        print(
            "Supported claims:",
            grounding_report["supported_claims"]
        )

        print(
            "Insufficient evidence:",
            grounding_report[
                "insufficient_evidence_claims"
            ]
        )

        print(
            "Contradicted claims:",
            grounding_report["contradicted_claims"]
        )

        print(
            "Conflicting claims:",
            grounding_report["conflicting_claims"]
        )

        print(
            "Uncited claims:",
            grounding_report["uncited_claims"]
        )

        print(
            "Grounding score:",
            grounding_report["grounding_score"]
        )

        print("======================================\n")

    except Exception as error:

        print("\n========== GROUNDING ERROR ==========")

        print(f"Error type: {type(error).__name__}")

        print(f"Error details: {error}")

        print("=====================================\n")

        grounding_report = {
            "status": "validation_failed",
            "grounding_score": None,
            "message": (
                "Grounding validation could not be completed."
            )
        }

    # STEP 15: Return final response

    return {
        "message": "Answer generated successfully",
        "question": question,
        "answer": answer,
        "selected_document_ids": selected_ids,
        "total_sources": len(cited_sources),
        "total_retrieved_sources": len(sources),
        "context_stats": context_stats,
        "grounding": grounding_report,
        "sources": cited_sources
    }

