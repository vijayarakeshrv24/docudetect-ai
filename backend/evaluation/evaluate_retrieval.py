
import json
import csv
from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone
from statistics import mean

from app.services.embedding_service import (
    generate_embeddings
)

from app.services.vector_store import (
    search_chunks,
    keyword_search,
    hybrid_search,
    list_documents
)

from app.services.reranking_service import (
    rerank_chunks
)

from evaluation.retrieval_metrics import (
    extract_retrieved_pages,
    extract_expected_pages,
    calculate_retrieval_metrics,
    aggregate_retrieval_metrics
)


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "dataset.json"

REPORT_DIR = BASE_DIR / "reports"

TOP_K_VALUES = [1, 3, 5, 10]

CANDIDATE_K = 20

STRATEGIES = [
    "semantic",
    "bm25",
    "hybrid",
    "hybrid_reranked"
]


# ==========================================
# LOAD EVALUATION DATASET
# ==========================================

def load_dataset():

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# ==========================================
# EXECUTION TIMER
# ==========================================

def timed_call(function, *args, **kwargs):

    start = perf_counter()

    result = function(*args, **kwargs)

    elapsed_ms = (
        perf_counter() - start
    ) * 1000

    return result, elapsed_ms


# ==========================================
# RUN RETRIEVAL STRATEGIES
# ==========================================

def run_retrieval_strategies(
    question,
    document_ids
):

    # Generate question embedding

    embeddings, embedding_ms = timed_call(
        generate_embeddings,
        [question]
    )

    question_embedding = embeddings[0]

    # --------------------------------------
    # Strategy 1: Semantic search
    # --------------------------------------

    semantic_results, semantic_ms = timed_call(
        search_chunks,
        question_embedding,
        top_k=CANDIDATE_K,
        document_ids=document_ids
    )

    # --------------------------------------
    # Strategy 2: BM25 keyword search
    # --------------------------------------

    bm25_results, bm25_ms = timed_call(
        keyword_search,
        question,
        top_k=CANDIDATE_K,
        document_ids=document_ids
    )

    # --------------------------------------
    # Strategy 3: Hybrid search
    # --------------------------------------

    hybrid_results, hybrid_ms = timed_call(
        hybrid_search,
        question,
        question_embedding,
        top_k=CANDIDATE_K,
        document_ids=document_ids
    )

    # --------------------------------------
    # Strategy 4: Hybrid + reranking
    # --------------------------------------

    reranked_results, reranking_ms = timed_call(
        rerank_chunks,
        question,
        hybrid_results,
        top_k=CANDIDATE_K
    )

    return {
        "semantic": {
            "chunks": semantic_results,
            "latency_ms": (
                embedding_ms + semantic_ms
            )
        },

        "bm25": {
            "chunks": bm25_results,
            "latency_ms": bm25_ms
        },

        "hybrid": {
            "chunks": hybrid_results,
            "latency_ms": (
                embedding_ms + hybrid_ms
            )
        },

        "hybrid_reranked": {
            "chunks": reranked_results,
            "latency_ms": (
                embedding_ms
                + hybrid_ms
                + reranking_ms
            )
        }
    }


# ==========================================
# FORMAT PAGE REFERENCES
# ==========================================

def format_pages(pages, filenames):

    return [
        {
            "document_id": document_id,
            "filename": filenames.get(
                document_id,
                "Unknown document"
            ),
            "page_number": page_number
        }

        for document_id, page_number in pages
    ]


# ==========================================
# EVALUATE A SINGLE QUESTION
# ==========================================

def evaluate_case(case, filenames):

    question = case["question"]

    document_ids = case["document_ids"]

    if document_ids is None:

        document_ids = sorted(filenames.keys())

    expected_pages = extract_expected_pages(
        case["expected_evidence"]
    )

    strategy_results = run_retrieval_strategies(
        question,
        document_ids
    )

    evaluations = []

    for strategy, result in strategy_results.items():

        chunks = result["chunks"]

        retrieved_pages = extract_retrieved_pages(
            chunks
        )

        allowed_ids = set(document_ids)

        unexpected_ids = {
            document_id
            for document_id, _ in retrieved_pages
            if document_id not in allowed_ids
        }

        if unexpected_ids:

            raise RuntimeError(
                f"Document filter violation: "
                f"{case['id']} | {strategy} | "
                f"{unexpected_ids}"
            )

        metrics_by_k = {}

        for k in TOP_K_VALUES:

            metrics_by_k[str(k)] = (
                calculate_retrieval_metrics(
                    retrieved_pages,
                    expected_pages,
                    k=k
                )
            )

        matched_pages = (
            set(retrieved_pages[:5])
            & expected_pages
        )

        missing_pages = (
            expected_pages - matched_pages
        )

        evaluation = {
            "case_id": case["id"],
            "category": case["category"],
            "question": question,
            "strategy": strategy,
            "selected_document_ids": document_ids,
            "retrieved_chunks": len(chunks),
            "unique_retrieved_pages": len(
                retrieved_pages
            ),
            "latency_ms": round(
                result["latency_ms"],
                2
            ),
            "expected_evidence": format_pages(
                sorted(expected_pages),
                filenames
            ),
            "retrieved_evidence": format_pages(
                retrieved_pages,
                filenames
            ),
            "matched_evidence_at_5": format_pages(
                sorted(matched_pages),
                filenames
            ),
            "missing_evidence_at_5": format_pages(
                sorted(missing_pages),
                filenames
            ),
            "metrics": metrics_by_k
        }

        evaluations.append(evaluation)

    return evaluations


# ==========================================
# AGGREGATE STRATEGY RESULTS
# ==========================================

def build_summary(results):

    summary = {}

    for strategy in STRATEGIES:

        strategy_results = [
            result
            for result in results
            if result["strategy"] == strategy
        ]

        if not strategy_results:

            continue

        strategy_summary = {
            "evaluated_cases": len(
                strategy_results
            ),
            "average_latency_ms": round(
                mean(
                    result["latency_ms"]
                    for result in strategy_results
                ),
                2
            ),
            "metrics": {}
        }

        for k in TOP_K_VALUES:

            metrics = [
                result["metrics"][str(k)]
                for result in strategy_results
            ]

            strategy_summary["metrics"][str(k)] = (
                aggregate_retrieval_metrics(metrics)
            )

        summary[strategy] = strategy_summary

    return summary


# ==========================================
# PRINT INDIVIDUAL RESULTS
# ==========================================

def print_case_results(results):

    for result in results:

        metrics = result["metrics"]["5"]

        print(
            f"  {result['strategy']:<20} | "
            f"Hit@5: {metrics['hit_rate']:.2f} | "
            f"Precision@5: {metrics['precision']:.2f} | "
            f"Recall@5: {metrics['recall']:.2f} | "
            f"RR@5: {metrics['reciprocal_rank']:.2f} | "
            f"{result['latency_ms']:.2f} ms"
        )


# ==========================================
# PRINT FINAL COMPARISON
# ==========================================

def print_summary(summary):

    for k in TOP_K_VALUES:

        print(
            f"\n========== RESULTS AT K={k} =========="
        )

        print(
            f"{'Strategy':<20}"
            f"{'Hit Rate':>12}"
            f"{'Precision':>12}"
            f"{'Recall':>12}"
            f"{'MRR':>12}"
            f"{'Latency(ms)':>15}"
        )

        print("-" * 83)

        for strategy, result in summary.items():

            metrics = result["metrics"][str(k)]

            print(
                f"{strategy:<20}"
                f"{metrics['hit_rate']:>12.4f}"
                f"{metrics['mean_precision']:>12.4f}"
                f"{metrics['mean_recall']:>12.4f}"
                f"{metrics['mrr']:>12.4f}"
                f"{result['average_latency_ms']:>15.2f}"
            )


# ==========================================
# GENERATE JSON REPORT
# ==========================================

def save_json_report(report):

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    path = REPORT_DIR / "retrieval_report.json"

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    return path


# ==========================================
# GENERATE CSV REPORT
# ==========================================

def save_csv_report(summary):

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    path = REPORT_DIR / "retrieval_report.csv"

    fieldnames = [
        "strategy",
        "k",
        "evaluated_cases",
        "hit_rate",
        "mean_precision",
        "mean_recall",
        "mrr",
        "average_latency_ms"
    ]

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for strategy, result in summary.items():

            for k, metrics in result["metrics"].items():

                writer.writerow({
                    "strategy": strategy,
                    "k": k,
                    **metrics,
                    "average_latency_ms": (
                        result["average_latency_ms"]
                    )
                })

    return path


# ==========================================
# MAIN EVALUATION RUNNER
# ==========================================

def evaluate_retrieval():

    dataset = load_dataset()

    cases = dataset["cases"]

    answerable_cases = [
        case
        for case in cases
        if not case["should_abstain"]
    ]

    skipped_cases = [
        case["id"]
        for case in cases
        if case["should_abstain"]
    ]

    documents = list_documents()

    filenames = {
        document["document_id"]: document["filename"]
        for document in documents
    }

    if not filenames:

        raise RuntimeError(
            "No indexed documents found."
        )

    if not answerable_cases:

        raise RuntimeError(
            "No answerable evaluation cases found."
        )

    # Verify document references

    for case in answerable_cases:

        selected_ids = case["document_ids"]

        if selected_ids is not None:

            invalid_ids = (
                set(selected_ids)
                - set(filenames)
            )

            if invalid_ids:

                raise RuntimeError(
                    f"Invalid document IDs in "
                    f"{case['id']}: {invalid_ids}"
                )

        for evidence in case["expected_evidence"]:

            if evidence["document_id"] not in filenames:

                raise RuntimeError(
                    f"Missing expected evidence document "
                    f"in {case['id']}"
                )

    print("\n========== RETRIEVAL EVALUATION ==========")

    print(f"Dataset: {dataset['dataset_name']}")
    print(f"Version: {dataset['version']}")
    print(f"Total cases: {len(cases)}")
    print(f"Answerable cases: {len(answerable_cases)}")
    print(f"Skipped abstention cases: {len(skipped_cases)}")
    print(f"Strategies: {len(STRATEGIES)}")
    print(f"Candidate chunks: {CANDIDATE_K}")
    print(f"Top-K values: {TOP_K_VALUES}")

    # Warm up local models and retrieval services

    print("\nWarming up retrieval services...")

    warmup_case = answerable_cases[0]

    warmup_ids = warmup_case["document_ids"]

    if warmup_ids is None:

        warmup_ids = sorted(filenames.keys())

    run_retrieval_strategies(
        warmup_case["question"],
        warmup_ids
    )

    print("Warm-up completed.")

    all_results = []

    start_time = perf_counter()

    for index, case in enumerate(
        answerable_cases,
        start=1
    ):

        print(
            f"\n[{index}/{len(answerable_cases)}] "
            f"{case['id']}"
        )

        print(f"Question: {case['question']}")

        results = evaluate_case(
            case,
            filenames
        )

        all_results.extend(results)

        print_case_results(results)

    total_elapsed_seconds = (
        perf_counter() - start_time
    )

    summary = build_summary(all_results)

    print_summary(summary)

    report = {
        "dataset_name": dataset["dataset_name"],
        "dataset_version": dataset["version"],
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "configuration": {
            "candidate_k": CANDIDATE_K,
            "top_k_values": TOP_K_VALUES,
            "evaluation_level": "unique_document_pages",
            "strategies": STRATEGIES,
            "groq_api_calls": 0,
            "warmup_excluded": True
        },
        "total_dataset_cases": len(cases),
        "evaluated_cases": len(answerable_cases),
        "skipped_cases": skipped_cases,
        "total_strategy_evaluations": len(
            all_results
        ),
        "total_elapsed_seconds": round(
            total_elapsed_seconds,
            2
        ),
        "summary": summary,
        "case_results": all_results
    }

    json_path = save_json_report(report)

    csv_path = save_csv_report(summary)

    print("\n========== FINAL SUMMARY ==========")

    print(f"Evaluated questions: {len(answerable_cases)}")

    print(
        f"Strategy evaluations: "
        f"{len(all_results)}"
    )

    print(
        f"Total evaluation time: "
        f"{total_elapsed_seconds:.2f} seconds"
    )

    print("Groq API calls: 0")

    print(f"\nJSON report: {json_path}")
    print(f"CSV report: {csv_path}")

    print("\nRetrieval evaluation completed successfully.")


if __name__ == "__main__":

    evaluate_retrieval()
