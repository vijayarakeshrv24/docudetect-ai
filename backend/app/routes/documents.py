
from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.document_processor import extract_pdf_text
from app.services.text_chunker import create_chunks
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import (
    store_chunks,
    list_documents,
    get_document_details,
    delete_document,
    get_knowledge_base_stats
)   


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)


# API 1: Upload and process a PDF document
@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    try:

        # Step 1: Read uploaded file
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        # Step 2: Extract text from PDF
        pages = extract_pdf_text(content)

        if not pages:
            raise HTTPException(
                status_code=422,
                detail="No extractable text found in PDF"
            )

        # Step 3: Create text chunks
        chunks = create_chunks(pages)

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="Unable to create text chunks"
            )

        # Step 4: Generate embeddings
        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        embeddings = generate_embeddings(texts)

        # Step 5: Store chunks in ChromaDB
        document_id = store_chunks(
            chunks,
            embeddings,
            file.filename
        )

        # Step 6: Return upload information
        return {
            "message": "PDF processed and stored successfully",
            "document_id": document_id,
            "filename": file.filename,
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "stored_vectors": len(embeddings)
        }

    except HTTPException:
        raise

    except Exception as error:

        print(f"PDF processing error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to process the uploaded PDF"
        )


# API 2: List all uploaded documents
@router.get("/")
def get_documents():

    try:

        documents = list_documents()

        return {
            "message": "Documents retrieved successfully",
            "total_documents": len(documents),
            "documents": documents
        }

    except Exception as error:

        print(f"Document retrieval error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve documents"
        )
    
# API 5: Knowledge base statistics
@router.get("/stats")
def get_stats():

    try:

        stats = get_knowledge_base_stats()

        return {
            "message": "Knowledge base statistics retrieved successfully",
            "stats": stats
        }

    except Exception as error:

        print(f"Statistics retrieval error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve knowledge base statistics"
        )

# API 3: Get individual document details
@router.get("/{document_id}")
def get_document(document_id: str):

    try:
        document = get_document_details(
            document_id
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        return {
            "message": "Document retrieved successfully",
            "document": document
        }

    except HTTPException:
        raise

    except Exception as error:

        print(f"Document details error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve document details"
        )


# API 4: Delete a document
@router.delete("/{document_id}")
def remove_document(document_id: str):

    try:

        deleted_document = delete_document(
            document_id
        )

        if deleted_document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        return {
            "message": "Document deleted successfully",
            "document": deleted_document
        }

    except HTTPException:
        raise

    except Exception as error:

        print(f"Document deletion error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete document"
        )
    
