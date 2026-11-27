# System architecture

## Document ingestion

```mermaid
flowchart LR
    PDF[Text PDF] --> Extract[pypdf page extraction]
    Extract --> Chunk[1000-character chunks / 200 overlap]
    Chunk --> Emb[384-dimensional embeddings]
    Emb --> Store[(ChromaDB)]
```

`document_processor.py` extracts nonempty pages; `text_chunker.py` creates overlapping chunks with page and chunk identifiers. `embedding_service.py` uses `all-MiniLM-L6-v2`. `vector_store.py` persists text, vectors and metadata including document ID, filename, page number and chunk identifiers. Indexed page counts refer to pages with extractable text.

## Research pipeline

```mermaid
flowchart TD
    Q[Question and selected document IDs] --> S[Validate scope]
    S --> H[Semantic and BM25 hybrid retrieval]
    S --> B[Additional BM25 candidates]
    H --> F[RRF candidate fusion]
    B --> F
    F --> R[Cross-encoder rerank and preserve seeds]
    R --> E[Comparison, neighbor and structural expansion]
    E --> FR[Final reranking]
    FR --> C[Deduplicate and select budgeted context]
    C --> G[Groq generation with source IDs]
    G --> V[Validate citations]
    V --> N[Claim-level grounding]
    N --> A[Answer, sources, evidence and report]
```

`retrieval_service.py` coordinates retrieval. The default candidate pool is 40, initial rerank pool 20, top K 5, preserved seeds 5, neighbor window 1. RRF uses a rank constant of 60. Cross-encoder reranking uses `cross-encoder/ms-marco-MiniLM-L-6-v2`. Comparison queries can expand candidates per selected document; module-related questions can retrieve structural headings. All retrieval stages enforce document scope.

`context_manager.py` deduplicates by document/chunk ID and selects context within an estimated 4,400-token budget using `o200k_base`. Comparison queries reserve evidence for each required document when possible. The estimate is not a guarantee of provider token limits.

`llm_services.py` calls Groq with `openai/gpt-oss-120b`. Prompts instruct the model to use retrieved evidence, cite facts and abstain when information is unavailable. Prompt instructions do not guarantee immunity to hallucinations or prompt injection.

## Evidence verification

```mermaid
flowchart TD
    A[Generated answer] --> C[Normalize and validate citation IDs]
    C --> X[Extract claims]
    X --> E[Evaluate cited chunks]
    E --> F[Evaluate focused passages]
    F --> J[Combined evidence fallback when applicable]
    J --> S[Aggregate claim statuses and scores]
```

`citation_service.py` validates references against retrieved sources. `claim_extractor.py` handles prose, bullets and tables. `evidence_selector.py` identifies relevant passages within cited chunks. `grounding_service.py` uses embedding relevance and `cross-encoder/nli-deberta-v3-small` to classify support, contradiction or insufficient evidence; conflicting and uncited claims are also represented. Combined evidence is evaluated when individual sources are insufficient and eligible. Grounding score is supported claims divided by total extracted claims; direct citation coverage is a separate measure. Neither is measured answer accuracy.

## Frontend

React routes are lazy loaded under a shared layout. Document selection is persisted in localStorage; question scope is captured for each turn and retry. The Ask page displays citations and grounding in collapsed panels, with an evidence inspector for source excerpts. Each question is independent. The evaluation page reads saved reports, not live telemetry.

## Operational boundaries

ChromaDB is local persistent storage. BM25 indexing is rebuilt for queries, and local cross-encoder inference adds latency. The Groq API is an external dependency with quotas. The application does not implement authentication or tenant isolation; restrict access and do not expose sensitive documents or reports. Production deployment needs persistent storage, sufficient model memory, secure secret configuration and API routing.
