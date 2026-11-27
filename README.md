# DocuDetect AI

**Evidence-Grounded Technical Documentation Intelligence**

A full-stack Retrieval-Augmented Generation (RAG) research workspace for asking questions across technical PDFs, inspecting supporting passages and evaluating retrieval and answer grounding.

## Why DocuDetect?

Technical reports contain information distributed across pages and documents. Keyword search alone can miss related concepts, while an LLM without document evidence may invent details. DocuDetect combines lexical and semantic retrieval, reranking, context engineering and automated evidence verification to make answers more inspectable.

## Features

- Upload, index, inspect and delete text-based PDFs.
- Research all indexed documents or a selected subset.
- Semantic and BM25 retrieval with reciprocal rank fusion (RRF).
- Cross-encoder reranking, neighboring chunks and structural expansion.
- Token-budgeted context selection with document coverage for comparison queries.
- Groq-powered answers with validated source IDs, page references and evidence excerpts.
- Claim-level natural language inference (NLI), focused passages and combined-evidence checks.
- Evaluation dashboard for saved retrieval and answer experiments.
- Responsive React workspace with route-based lazy loading.

## Architecture

```mermaid
flowchart TD
    UI[React research workspace] --> API[FastAPI REST API]
    API --> Upload[PDF extraction and chunking]
    Upload --> Embed[Sentence Transformer embeddings]
    Embed --> DB[(Persistent ChromaDB)]
    API --> Retrieve[Hybrid retrieval and reranking]
    DB --> Retrieve
    Retrieve --> Context[Context expansion and token budget]
    Context --> LLM[Groq GPT-OSS 120B]
    LLM --> Cite[Citation validation]
    Cite --> NLI[Claim extraction and NLI verification]
    NLI --> UI
    API --> Reports[Saved evaluation reports]
    Reports --> UI
```

See [Architecture](docs/ARCHITECTURE.md) for the detailed pipeline.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript 6, Tailwind CSS 4, Vite 8, React Router 7 |
| UI and visualization | Lucide React, React Markdown, Remark GFM, Recharts 3 |
| Backend | Python, FastAPI, Uvicorn |
| Document processing | pypdf |
| Retrieval | Sentence Transformers, ChromaDB, rank-bm25, NumPy |
| Models | all-MiniLM-L6-v2, ms-marco-MiniLM-L-6-v2, nli-deberta-v3-small |
| Generation | Groq API, openai/gpt-oss-120b |
| Context budgeting | tiktoken |
| ML runtime | PyTorch |

## Development benchmark

| Metric | Result |
|---|---:|
| Baseline page recall | 55.56% |
| Optimized page recall | 77.78% |
| Recall improvement | +22.22 percentage points |
| Optimized document coverage | 100% |
| Candidate pool experiments | 144 |
| Successful answer requests | 10/12 |
| Mean automated grounding score | 38.56% |
| Mean literal fact coverage | 63.89% |
| Mean successful answer latency | 25.55 s |

These are historical development-set results, not independent accuracy estimates. The answer benchmark is partial (one failed request and one pending). See [Evaluation](docs/EVALUATION.md).

## Getting started

Prerequisites: Git, Python (development environment used Python 3.12), a Node.js version compatible with Vite 8, npm, internet access for initial model downloads and Groq, and a Groq API key. CPU inference is supported but may be slow; model downloads and memory use can be substantial.

### Backend (Windows PowerShell)

From the repository root:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `GROQ_API_KEY` in `backend/.env` using your own key. Never commit it.

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000 — Swagger: http://127.0.0.1:8000/docs

### Frontend (separate terminal)

From the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 (or the URL printed by Vite). The development proxy forwards `/api` and `/health` to port 8000.

Upload your own text-based PDFs before asking questions. Local ChromaDB data is intentionally excluded from Git. Saved evaluation reports, if included, are historical and do not require new LLM calls to display.

### Verification

Backend (from `backend`):

```powershell
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe -m compileall -q app
```

Frontend (from `frontend`):

```powershell
npm run lint
npm run build
npm run preview
```

Keep the backend running during local preview. Production hosting must route `/api` and `/health` to the backend and support SPA route fallback; the Vite development proxy is not a production hosting solution.

## Repository structure

```text
backend/
  app/
    main.py
    routes/           # documents, search, ask, evaluation
    services/         # ingestion, retrieval, LLM, citations, grounding
  evaluation/         # dataset, metrics, experiment scripts, saved reports
  test_*.py           # component and integration checks
  .env.example
  requirements.txt
frontend/
  src/
    components/       # ask, documents, layout, ui
    hooks/            # conversation and document selection
    pages/            # dashboard, documents, ask, evaluation
    services/         # API integration
    types/            # TypeScript contracts
    App.tsx
  package.json
  package-lock.json
  vite.config.ts
docs/
  ARCHITECTURE.md
  EVALUATION.md
  API.md
README.md
```

## API reference

See [API documentation](docs/API.md) or the running FastAPI Swagger UI.

## Limitations and responsible use

- Text-based PDFs only; scanned PDFs require OCR, which is not implemented.
- Citations and NLI scores are evidence signals, not guarantees of correctness.
- Questions are processed independently; conversation history is session-local, not multi-turn LLM context.
- Original PDFs are not served by a page viewer; evidence consists of extracted chunks.
- Small development benchmark, incomplete page labels, partial answer evaluation and no measured manual accuracy.
- Python requirements are unpinned; reproducibility depends on the installed environment.
- No authentication, per-user isolation or application-level rate limiting. Intended for local or access-controlled demonstrations, not unrestricted public use.
- Retrieved document text is sent to Groq for generation. Upload only material you are authorized to process.

Future work: authentication and isolation, upload limits and rate limiting, OCR, independent evaluation, reproducible dependency locks and production monitoring.
