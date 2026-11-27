import re
import chromadb
from pathlib import Path
from uuid import uuid4
from rank_bm25 import BM25Okapi
# Store the database inside the backend folder
DB_PATH = Path(__file__).resolve().parents[2] / "chroma_db"

client = chromadb.PersistentClient(path=str(DB_PATH))

# Create or reuse our document collection
collection = client.get_or_create_collection(
    name="docudetect_documents",
    metadata={"hnsw:space": "cosine"}
)


def store_chunks(chunks, embeddings, filename):
    """
    Store text chunks, embeddings and metadata in ChromaDB.
    """

    document_id = str(uuid4())

    ids = [
        f"{document_id}_{chunk['chunk_id']}"
        for chunk in chunks
    ]

    documents = [
        chunk["text"]
        for chunk in chunks
    ]

    metadatas = [
        {
            "document_id": document_id,
            "filename": filename,
            "page_number": chunk["page_number"],
            "chunk_id": chunk["chunk_id"],
            "chunk_index": chunk["chunk_index"]
        }
        for chunk in chunks
    ]

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return document_id



def build_document_filter(document_ids=None):
    """Build a ChromaDB metadata filter for selected documents."""
    if document_ids is None:
        return {}
    if not document_ids:
        raise ValueError("Empty document selection")
    return {"where": {"document_id": {"$in": document_ids}}}


def search_chunks(query_embedding, top_k=5, document_ids=None):

    if document_ids == []:
        return []

    filters = build_document_filter(document_ids)
    total_chunks = (
        len(collection.get(include=[], **filters)["ids"])
        if filters else collection.count()
    )

    if total_chunks == 0:
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_chunks),
        include=["documents", "metadatas", "distances"],
        **filters
    )

    retrieved_chunks = []

    for i in range(len(results["ids"][0])):

        retrieved_chunks.append({
            "id": results["ids"][0][i],
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        })

    return retrieved_chunks



def get_chunks_by_page(document_id, page_numbers):
    """
    Retrieve all stored chunks for selected pages
    of a particular document.
    """

    results = collection.get(
        where={
            "document_id": document_id
        },
        include=["documents", "metadatas"]
    )

    page_chunks = []

    for text, metadata in zip(
        results["documents"],
        results["metadatas"]
    ):
        if metadata["page_number"] in page_numbers:
            page_chunks.append({
                "page_number": metadata["page_number"],
                "chunk_id": metadata["chunk_id"],
                "chunk_index": metadata["chunk_index"],
                "text": text
            })

    page_chunks.sort(
        key=lambda item: (
            item["page_number"],
            item["chunk_index"]
        )
    )

    return page_chunks


def tokenize(text):
    """
    Convert text into lowercase searchable words.
    """

    return re.findall(r"\b[\w.]+\b", text.lower())


def keyword_search(query, top_k=10, document_ids=None):
    """
    Retrieve chunks using BM25 keyword matching.
    """

    if document_ids == []:
        return []

    results = collection.get(
        include=["documents", "metadatas"],
        **build_document_filter(document_ids)
    )

    documents = results["documents"]
    metadatas = results["metadatas"]
    ids = results["ids"]

    if not documents:
        return []

    # Tokenize every stored document chunk
    tokenized_documents = [
        tokenize(document)
        for document in documents
    ]

    # Build the BM25 search index
    bm25 = BM25Okapi(tokenized_documents)

    # Tokenize the user's question
    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    # Calculate keyword relevance scores
    scores = bm25.get_scores(query_tokens)

    # Rank chunks from highest to lowest score
    ranked_indices = sorted(
        range(len(scores)),
        key=lambda i: scores[i],
        reverse=True
    )

    keyword_results = []

    for index in ranked_indices:

        # Ignore chunks with no keyword relevance
        if scores[index] <= 0:
            continue

        keyword_results.append({
            "id": ids[index],
            "text": documents[index],
            "metadata": metadatas[index],
            "keyword_score": float(scores[index])
        })

        if len(keyword_results) >= top_k:
            break

    return keyword_results


def hybrid_search(query, query_embedding, top_k=5, document_ids=None):
    """
    Combine semantic search and BM25 keyword search
    using Reciprocal Rank Fusion (RRF).
    """

    # Step 1: Semantic retrieval
    semantic_results = search_chunks(
        query_embedding,
        top_k=max(top_k * 2, 10),
        document_ids=document_ids
    )

    # Step 2: Keyword retrieval
    keyword_results = keyword_search(
        query,
        top_k=max(top_k * 2, 10),
        document_ids=document_ids
    )

    # Step 3: Combine rankings using RRF
    combined = {}

    rrf_constant = 60

    for rank, chunk in enumerate(semantic_results, start=1):

        chunk_id = chunk["id"]

        if chunk_id not in combined:
            combined[chunk_id] = {
                **chunk,
                "retrieval_methods": []
            }

        combined[chunk_id]["score"] = (
            combined[chunk_id].get("score", 0)
            + 1 / (rrf_constant + rank)
        )

        combined[chunk_id]["retrieval_methods"].append(
            "semantic"
        )

    for rank, chunk in enumerate(keyword_results, start=1):

        chunk_id = chunk["id"]

        if chunk_id not in combined:
            combined[chunk_id] = {
                **chunk,
                "retrieval_methods": []
            }

        combined[chunk_id]["score"] = (
            combined[chunk_id].get("score", 0)
            + 1 / (rrf_constant + rank)
        )

        combined[chunk_id]["retrieval_methods"].append(
            "keyword"
        )

    # Step 4: Sort combined results
    ranked_results = sorted(
        combined.values(),
        key=lambda item: item["score"],
        reverse=True
    )

    # Step 5: Return the best matching chunks
    return ranked_results[:top_k]

def get_neighboring_chunks(chunk, window=1):
    """
    Retrieve neighboring chunks from the same document.

    window=1 retrieves one previous and one next chunk.
    """

    metadata = chunk["metadata"]

    document_id = metadata["document_id"]
    chunk_id = metadata["chunk_id"]

    start_id = max(1, chunk_id - window)
    end_id = chunk_id + window

    results = collection.get(
        where={
            "document_id": document_id
        },
        include=["documents", "metadatas"]
    )

    neighboring_chunks = []

    for text, item_metadata in zip(
        results["documents"],
        results["metadatas"]
    ):

        current_id = item_metadata["chunk_id"]

        if start_id <= current_id <= end_id:
            neighboring_chunks.append({
                "text": text,
                "metadata": item_metadata
            })

    neighboring_chunks.sort(
        key=lambda item: item["metadata"]["chunk_id"]
    )

    return neighboring_chunks


def get_document_structure(document_id=None, *, document_ids=None):
    """Retrieve likely module headings and contents from selected documents."""
    if document_id is not None:
        if document_ids is not None:
            raise ValueError("Use document_id or document_ids, not both")
        document_ids = [document_id]

    if document_ids == []:
        return []

    results = collection.get(
        include=["documents", "metadatas"],
        **build_document_filter(document_ids)
    )

    structure_chunks = []

    for text, metadata in zip(results["documents"], results["metadatas"]):
        content = text.lower()
        has_numbered_heading = bool(re.search(
            r"(?m)^\s*\d+(?:\.\d+)+\s+[^\n]*\bmodules?\b",
            content
        ))
        has_module_section = bool(re.search(
            r"\b(?:proposed work modules|table of contents|table of content|system modules)\b",
            content
        ))

        if has_numbered_heading or has_module_section:
            structure_chunks.append({"text": text, "metadata": metadata})

    return structure_chunks


def list_documents():
    """
    Return all uploaded documents by grouping
    stored chunks using their document IDs.
    """

    results = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in results["metadatas"]:

        document_id = metadata["document_id"]

        if document_id not in documents:

            documents[document_id] = {
                "document_id": document_id,
                "filename": metadata["filename"],
                "pages": set(),
                "total_chunks": 0
            }

        documents[document_id]["pages"].add(
            metadata["page_number"]
        )

        documents[document_id]["total_chunks"] += 1

    document_list = []

    for document in documents.values():

        document_list.append({
            "document_id": document["document_id"],
            "filename": document["filename"],
            "total_pages": len(document["pages"]),
            "total_chunks": document["total_chunks"]
        })

    return document_list

def get_document_details(document_id):
    """
    Retrieve information about a specific document.
    """

    results = collection.get(
        where={
            "document_id": document_id
        },
        include=["metadatas"]
    )

    metadatas = results["metadatas"]

    if not metadatas:
        return None

    page_numbers = sorted({
        metadata["page_number"]
        for metadata in metadatas
    })

    return {
        "document_id": document_id,
        "filename": metadatas[0]["filename"],
        "total_pages": len(page_numbers),
        "total_chunks": len(metadatas),
        "total_vectors": len(results["ids"]),
        "page_numbers": page_numbers
    }

def delete_document(document_id):
    """
    Delete all chunks, embeddings and metadata
    belonging to a specific document.
    """

    # Step 1: Check whether the document exists
    document = get_document_details(document_id)

    if document is None:
        return None

    # Step 2: Delete all matching records
    collection.delete(
        where={
            "document_id": document_id
        }
    )

    # Step 3: Return deleted document information
    return {
        "document_id": document_id,
        "filename": document["filename"],
        "deleted_chunks": document["total_chunks"],
        "deleted_vectors": document["total_vectors"]
    }

def get_knowledge_base_stats():
    """
    Return overall statistics about the
    indexed knowledge base.
    """

    documents = list_documents()

    total_pages = sum(
        document["total_pages"]
        for document in documents
    )

    total_chunks = sum(
        document["total_chunks"]
        for document in documents
    )

    return {
        "total_documents": len(documents),
        "total_pages": total_pages,
        "total_chunks": total_chunks,
        "total_vectors": collection.count(),
        "embedding_model": "all-MiniLM-L6-v2",
        "embedding_dimensions": 384,
        "vector_database": "ChromaDB",
        "collection_name": collection.name
    }

