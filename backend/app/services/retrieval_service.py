"""Optimized retrieval, independent of FastAPI and evaluation labels."""
import re
from app.services.embedding_service import generate_embeddings
from app.services.vector_store import (
    hybrid_search, keyword_search, get_neighboring_chunks,
    get_document_structure,
)
from app.services.reranking_service import rerank_chunks
from app.services.context_manager import (
    select_context_chunks, chunk_key, DEFAULT_CONTEXT_BUDGET,
)

CANDIDATE_POOL = 40
RERANK_POOL = 20
PRESERVED_SEEDS = 5
NEIGHBOR_WINDOW = 1
RRF_CONSTANT = 60

class NoMatchingChunksError(Exception):
    pass


def fuse_candidates(*ranked_lists):
    fused = {}
    for ranked_list in ranked_lists:
        seen = set()
        for rank, chunk in enumerate(ranked_list, start=1):
            key = chunk_key(chunk)
            if key in seen:
                continue
            seen.add(key)
            if key not in fused:
                fused[key] = {**chunk, 'fusion_score': 0.0}
            fused[key]['fusion_score'] += 1 / (RRF_CONSTANT + rank)
    return sorted(fused.values(), key=lambda c: c['fusion_score'], reverse=True)


def merge_chunks(*chunk_lists):
    merged = {}
    for chunks in chunk_lists:
        for chunk in chunks:
            key = chunk_key(chunk)
            existing = merged.get(key)
            if existing is None or chunk.get('rerank_score', float('-inf')) > existing.get('rerank_score', float('-inf')):
                merged[key] = chunk
    return list(merged.values())


def retrieve_context(question, document_ids, top_k=5, *, stage_callback=None):
    """Return context chunks and stats; optional callback for evaluation."""
    selected_ids = list(dict.fromkeys(document_ids))
    if not selected_ids or not question.strip() or not 1 <= top_k <= 10:
        raise ValueError('Invalid retrieval request')
    allowed_ids = set(selected_ids)

    def record(name, chunks):
        if any(c['metadata']['document_id'] not in allowed_ids for c in chunks):
            raise RuntimeError('Document filter violation')
        if stage_callback is not None:
            stage_callback(name, chunks)

    embedding = generate_embeddings([question])[0]
    fused = fuse_candidates(
        hybrid_search(question, embedding, top_k=CANDIDATE_POOL, document_ids=selected_ids),
        keyword_search(question, top_k=CANDIDATE_POOL, document_ids=selected_ids),
    )
    record('fused_candidates', fused)
    seeds = merge_chunks(
        rerank_chunks(question, fused[:RERANK_POOL], top_k=top_k),
        fused[:PRESERVED_SEEDS],
    )
    record('preserved_seeds', seeds)
    comparison = len(selected_ids) > 1 and bool(re.search(
        r'\b(compare|comparison|contrast|differences|similarities|all|each|both|across)\b', question, re.I))
    local_seeds = []
    if comparison:
        for document_id in selected_ids:
            local = fuse_candidates(
                hybrid_search(question, embedding, top_k=10, document_ids=[document_id]),
                keyword_search(question, top_k=10, document_ids=[document_id]),
            )
            local_seeds.extend(merge_chunks(
                rerank_chunks(question, local[:5], top_k=1), local[:1]))
    seeds = merge_chunks(seeds, local_seeds)
    record('comparison_expansion', seeds)
    if not seeds:
        raise NoMatchingChunksError('No matching document chunks found')
    expanded = {}

    def add_chunk(chunk):
        if chunk['metadata']['document_id'] not in allowed_ids:
            raise RuntimeError('Document filter violation')
        key = chunk_key(chunk)
        existing = expanded.get(key)
        if existing is None or chunk.get('rerank_score', float('-inf')) > existing.get('rerank_score', float('-inf')):
            expanded[key] = chunk

    for chunk in seeds:
        add_chunk(chunk)
        for neighbor in get_neighboring_chunks(chunk, window=NEIGHBOR_WINDOW):
            add_chunk(neighbor)
    record('neighbor_expansion', list(expanded.values()))
    structural_query = bool(re.search(r'\bmodules?\b|proposed work', question, re.I))
    if structural_query:
        structure = get_document_structure(document_ids=selected_ids)
        relevant_ids = selected_ids if comparison else list(dict.fromkeys(
            c['metadata']['document_id'] for c in seeds))
        for document_id in relevant_ids:
            local = [c for c in structure if c['metadata']['document_id'] == document_id]
            for chunk in rerank_chunks(question, local, top_k=6):
                add_chunk(chunk)
                for neighbor in get_neighboring_chunks(chunk, window=1):
                    add_chunk(neighbor)
    record('structural_expansion', list(expanded.values()))
    candidates = list(expanded.values())
    ranked = rerank_chunks(question, candidates, top_k=len(candidates))
    record('final_reranking', ranked)
    result = select_context_chunks(ranked, token_budget=DEFAULT_CONTEXT_BUDGET,
                                   required_document_ids=selected_ids if comparison else [])
    record('final_context', result['chunks'])
    if result['stats']['estimated_context_tokens'] > DEFAULT_CONTEXT_BUDGET:
        raise RuntimeError('Context token budget exceeded')
    return {**result, 'comparison_query': comparison, 'structural_query': structural_query}
