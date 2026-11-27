
import json
import re

from pathlib import Path
from statistics import mean
from time import perf_counter

from app.services.embedding_service import (
    generate_embeddings
)

from app.services.vector_store import (
    hybrid_search,
    keyword_search,
    list_documents
)

from evaluation.retrieval_metrics import (
    extract_expected_pages,
    extract_retrieved_pages
)


BASE_DIR = Path(__file__).resolve().parent

POOL_SIZES = [10, 20, 30, 40]

STOP_WORDS = {
    "which", "what", "who", "how",
    "is", "are", "was", "were",
    "the", "a", "an", "of",
    "in", "on", "for", "to",
    "does", "do", "did",
    "it", "its", "and",
    "explain", "compare",
    "used", "using", "use"
}


def normalize_query(question):

    tokens = re.findall(
        r"\b[\w.-]+\b",
        question.lower()
    )

    filtered = [
        token
        for token in tokens
        if token not in STOP_WORDS
    ]

    return " ".join(filtered) or question


def measure_candidates(
    chunks,
    expected_pages,
    document_ids
):

    pages = set(
        extract_retrieved_pages(chunks)
    )

    unexpected_ids = {
        document_id
        for document_id, _ in pages
    } - set(document_ids)

    if unexpected_ids:

        raise RuntimeError(
            f"Document filter violation: {unexpected_ids}"
        )

    matched = pages & expected_pages

    return {
        "chunks": len(chunks),
        "unique_pages": len(pages),

        "recall": round(
            len(matched) / len(expected_pages),
            4
        ),

        "precision": round(
            len(matched) / len(pages),
            4
        ) if pages else 0.0,

        "hit": int(bool(matched)),

        "missing_pages": [
            {
                "document_id": document_id,
                "page_number": page
            }

            for document_id, page
            in sorted(expected_pages - pages)
        ]
    }


def evaluate_case(case, available_ids):

    question = case["question"]

    document_ids = (
        case["document_ids"]
        if case["document_ids"] is not None
        else sorted(available_ids)
    )

    expected_pages = extract_expected_pages(
        case["expected_evidence"]
    )

    if not document_ids or not expected_pages:

        raise RuntimeError(
            f"Invalid evaluation case: {case['id']}"
        )

    if set(document_ids) - available_ids:

        raise RuntimeError(
            f"Unknown document in {case['id']}"
        )

    queries = {
        "original": question,
        "normalized": normalize_query(question)
    }

    results = []

    print(f"\n{case['id']}: {question}")

    print(
        f"Normalized: {queries['normalized']}"
    )

    for query_type, query in queries.items():

        start = perf_counter()

        embedding = generate_embeddings(
            [query]
        )[0]

        embedding_ms = (
            perf_counter() - start
        ) * 1000

        for pool_size in POOL_SIZES:

            for strategy in ["hybrid", "bm25"]:

                start = perf_counter()

                if strategy == "hybrid":

                    chunks = hybrid_search(
                        query,
                        embedding,
                        top_k=pool_size,
                        document_ids=document_ids
                    )

                else:

                    chunks = keyword_search(
                        query,
                        top_k=pool_size,
                        document_ids=document_ids
                    )

                latency_ms = (
                    perf_counter() - start
                ) * 1000

                if strategy == "hybrid":

                    latency_ms += embedding_ms

                metrics = measure_candidates(
                    chunks,
                    expected_pages,
                    document_ids
                )

                result = {
                    "case_id": case["id"],
                    "question": question,
                    "search_query": query,
                    "query_type": query_type,
                    "strategy": strategy,
                    "pool_size": pool_size,
                    "latency_ms": round(
                        latency_ms, 2
                    ),
                    **metrics
                }

                results.append(result)

                print(
                    f"  {strategy:<8} | "
                    f"{query_type:<10} | "
                    f"Pool: {pool_size:>2} | "
                    f"Recall: {metrics['recall']:.4f} | "
                    f"Hit: {metrics['hit']} | "
                    f"{latency_ms:.2f} ms"
                )

    return results


def build_summary(results):

    summary = []

    for strategy in ["hybrid", "bm25"]:

        for query_type in [
            "original",
            "normalized"
        ]:

            for pool_size in POOL_SIZES:

                group = [
                    result
                    for result in results
                    if result["strategy"] == strategy
                    and result["query_type"] == query_type
                    and result["pool_size"] == pool_size
                ]

                if not group:
                    continue

                summary.append({
                    "strategy": strategy,
                    "query_type": query_type,
                    "pool_size": pool_size,

                    "evaluated_cases": len(group),

                    "mean_recall": round(
                        mean(
                            item["recall"]
                            for item in group
                        ), 4
                    ),

                    "hit_rate": round(
                        mean(
                            item["hit"]
                            for item in group
                        ), 4
                    ),

                    "mean_precision": round(
                        mean(
                            item["precision"]
                            for item in group
                        ), 4
                    ),

                    "average_latency_ms": round(
                        mean(
                            item["latency_ms"]
                            for item in group
                        ), 2
                    )
                })

    return summary


def main():

    with open(
        BASE_DIR / "dataset.json",
        encoding="utf-8"
    ) as file:

        dataset = json.load(file)

    cases = [
        case
        for case in dataset["cases"]
        if not case["should_abstain"]
    ]

    available_ids = {
        document["document_id"]
        for document in list_documents()
    }

    if not cases or not available_ids:

        raise RuntimeError(
            "Dataset or knowledge base is empty."
        )

    print(
        "\n========== CANDIDATE POOL EXPERIMENT =========="
    )

    print(f"Questions: {len(cases)}")
    print(f"Pool sizes: {POOL_SIZES}")
    print("Groq API calls: 0")

    print("\nWarming up retrieval services...")

    warmup = cases[0]

    warmup_ids = (
        warmup["document_ids"]
        if warmup["document_ids"] is not None
        else sorted(available_ids)
    )

    embedding = generate_embeddings(
        [warmup["question"]]
    )[0]

    hybrid_search(
        warmup["question"],
        embedding,
        top_k=10,
        document_ids=warmup_ids
    )

    print("Warm-up completed.")

    results = []

    start = perf_counter()

    for case in cases:

        results.extend(
            evaluate_case(
                case,
                available_ids
            )
        )

    elapsed = perf_counter() - start

    summary = build_summary(results)

    print(
        "\n========== EXPERIMENT SUMMARY =========="
    )

    print(
        f"{'Strategy':<10}"
        f"{'Query':<13}"
        f"{'Pool':>6}"
        f"{'Recall':>12}"
        f"{'Hit Rate':>12}"
        f"{'Precision':>12}"
        f"{'Latency(ms)':>15}"
    )

    print("-" * 80)

    for item in summary:

        print(
            f"{item['strategy']:<10}"
            f"{item['query_type']:<13}"
            f"{item['pool_size']:>6}"
            f"{item['mean_recall']:>12.4f}"
            f"{item['hit_rate']:>12.4f}"
            f"{item['mean_precision']:>12.4f}"
            f"{item['average_latency_ms']:>15.2f}"
        )

    report_dir = BASE_DIR / "reports"

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        report_dir
        / "candidate_pool_report.json"
    )

    report = {
        "dataset_name": dataset["dataset_name"],
        "dataset_version": dataset["version"],
        "evaluated_cases": len(cases),
        "pool_sizes": POOL_SIZES,
        "total_experiments": len(results),
        "total_elapsed_seconds": round(elapsed, 2),
        "groq_api_calls": 0,
        "summary": summary,
        "case_results": results
    }

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\n========== FINAL SUMMARY ==========")

    print(f"Total experiments: {len(results)}")
    print(f"Execution time: {elapsed:.2f} seconds")
    print("Groq API calls: 0")
    print(f"Report: {report_path}")

    print(
        "\nCandidate pool experiment completed successfully."
    )


if __name__ == "__main__":

    main()
