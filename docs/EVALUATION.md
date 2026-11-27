# Experimental evaluation

## Dataset and methodology

The development dataset contains 12 questions over three technical reports: nine answerable questions and three intended abstention cases. Retrieval evaluation uses labelled document/page pairs and deduplicates retrieved pages. Metrics include hit rate, recall, precision, reciprocal rank, document coverage and latency. The labels may be incomplete and the dataset was used during optimization; it is not an independent test set.

## Retrieval experiments

| Strategy | Recall @5 | Hit rate @5 |
|---|---:|---:|
| Semantic | 30.56% | 44.44% |
| BM25 | 55.56% | 77.78% |
| Hybrid | 36.11% | 55.56% |
| Hybrid + reranking | 36.11% | 55.56% |

BM25 was strongest at K=5 on this dataset. The separate production-pipeline optimization experiment evaluated nine paired cases:

| Metric | Baseline | Optimized |
|---|---:|---:|
| Mean page recall | 55.56% | 77.78% |
| Hit rate | 55.56% | 77.78% |
| Mean precision | 10.32% | 13.18% |
| Document coverage | 100% | 100% |
| Mean context tokens | 3655.56 | 3516.89 |
| Mean retrieval latency | 2.98 s | 3.43 s |

Two cases improved, seven were unchanged, none degraded. Recall and hit-rate targets (80% and 90%) were not met. Candidate-pool analysis comprised 144 experiments; larger pools improved candidate recall, but final context selection can still discard relevant evidence.

## Answer evaluation

| Metric | Historical result |
|---|---:|
| Successful requests | 10 of 12 |
| Failed requests | 1 |
| Pending requests | 1 |
| Mean automated grounding | 38.56% |
| Mean literal fact coverage | 63.89% |
| Mean successful request latency | 25.55 s |
| Manual accuracy | Not available |

A successful request means completion, not correctness. Literal fact coverage measures expected phrase matching and may miss paraphrases. NLI grounding can produce false negatives or false positives. Only one abstention request completed successfully; the partial benchmark cannot establish general abstention reliability.

## Experiment artifacts

Scripts under `backend/evaluation/` include `validate_dataset.py`, `evaluate_retrieval.py`, `evaluate_production_retrieval.py`, `test_candidate_pool.py`, `test_optimized_retrieval.py`, `evaluate_answers.py` and `retrieval_metrics.py`. The evaluation dashboard reads five JSON reports: retrieval, production retrieval, candidate pool, optimized retrieval and answer.

The original benchmark depends on the original authorized documents, their indexed IDs and model/provider configuration. A fresh clone does not include ChromaDB data. Re-indexing documents generates new IDs; dataset references must be updated before reproducing experiments. Review and sanitize dataset/report contents before publication. Do not rerun paid or quota-limited answer experiments simply to view the dashboard.
