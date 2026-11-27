# REST API reference

Local base URL: `http://127.0.0.1:8000`. Interactive schema: `/docs`. The running OpenAPI schema is authoritative for exact response contracts.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health |
| POST | `/api/documents/upload` | Upload PDF as multipart file |
| GET | `/api/documents/` | List indexed documents |
| GET | `/api/documents/stats` | Knowledge base statistics |
| GET | `/api/documents/{document_id}` | Document details |
| DELETE | `/api/documents/{document_id}` | Delete indexed chunks and vectors |
| POST | `/api/search/query` | Semantic search |
| POST | `/api/ask/` | Evidence-grounded answer |
| GET | `/api/evaluation/reports` | Saved report availability |
| GET | `/api/evaluation/overview` | Report summaries |
| GET | `/api/evaluation/reports/{report_name}` | Full saved report |

## Ask request

```json
{
  "question": "Which database is used in the project?",
  "top_k": 5,
  "document_ids": ["replace-with-an-indexed-document-id"]
}
```

`question` must be nonblank; `top_k` is 1–10. Omit `document_ids` or use null for all indexed documents; an empty list is invalid. The frontend sends an explicit snapshot of selected IDs.

Response includes `message`, `question`, `answer`, `selected_document_ids`, `total_sources`, `total_retrieved_sources`, `context_stats`, `grounding` and `sources`. Each cited source includes source ID, citation, filename, page number, document ID, chunk ID and evidence text. Context source count represents chunks sent to generation, not all initial candidates.

Grounding includes claim details, supported/insufficient/contradicted/conflicting/uncited counts, grounding score and citation coverage when applicable. Verification can fail independently of generation.

## Evaluation reports

Allowed report names: `retrieval`, `production_retrieval`, `candidate_pool`, `optimized_retrieval`, `answer`. Overview excludes case-level results; individual report endpoints return the saved report including case details. These endpoints do not call Groq.

## Error handling

Depending on the endpoint, invalid inputs return 400 or 422, missing documents or reports return 404, provider rate limits return 429, provider failures return 502, connection failures return 503 and provider timeouts return 504. Unexpected processing failures can return 500. Inspect Swagger and the response detail for the actual error.

## Security

The API has no built-in authentication or tenant isolation. Restrict network access for demonstrations. Do not publish private documents or raw evaluation data. Configure provider secrets only on the backend.
