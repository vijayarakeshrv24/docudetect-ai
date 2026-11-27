
import json
import re
import csv

from pathlib import Path
from statistics import mean
from time import perf_counter

from app.services.embedding_service import (
    generate_embeddings
)

from app.services.vector_store import (
    hybrid_search,
    keyword_search,
    get_neighboring_chunks,
    get_document_structure,
    list_documents
)

from app.services.reranking_service import (
    rerank_chunks
)

from app.services.context_manager import (
    select_context_chunks,
    chunk_key,
    DEFAULT_CONTEXT_BUDGET
)

from evaluation.retrieval_metrics import (
    extract_expected_pages
)

from evaluation.evaluate_production_retrieval import (
    evaluate_stage,
    run_production_retrieval
)


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

CANDIDATE_POOL = 40

RERANK_POOL = 20

TOP_K = 5

PRESERVED_SEEDS = 5

NEIGHBOR_WINDOW = 1

RRF_CONSTANT = 60

CONTEXT_BUDGET = DEFAULT_CONTEXT_BUDGET


# ==========================================
# CANDIDATE FUSION
# ==========================================

def fuse_candidates(*ranked_lists):

    fused = {}

    for ranked_list in ranked_lists:

        seen = set()

        for rank, chunk in enumerate(
            ranked_list,
            start=1
        ):

            key = chunk_key(chunk)

            if key in seen:
                continue

            seen.add(key)

            if key not in fused:

                fused[key] = {
                    **chunk,
                    "fusion_score": 0.0
                }

            fused[key]["fusion_score"] += (
                1 / (RRF_CONSTANT + rank)
            )

    return sorted(
        fused.values(),
        key=lambda chunk: chunk["fusion_score"],
        reverse=True
    )


# ==========================================
# MERGE AND DEDUPLICATE
# ==========================================

def merge_chunks(*chunk_lists):

    merged = {}

    for chunks in chunk_lists:

        for chunk in chunks:

            key = chunk_key(chunk)

            existing = merged.get(key)

            if existing is None:

                merged[key] = chunk

            elif chunk.get(
                "rerank_score", float("-inf")
            ) > existing.get(
                "rerank_score", float("-inf")
            ):

                merged[key] = chunk

    return list(merged.values())


# ==========================================
# OPTIMIZED RETRIEVAL PIPELINE
# ==========================================

def run_optimized_retrieval(
    question,
    selected_ids,
    expected_pages
):

    stages = {}

    allowed_ids = set(selected_ids)

    def record_stage(name, chunks, start):

        latency = (
            perf_counter() - start
        ) * 1000

        stages[name] = {
            **evaluate_stage(
                chunks,
                expected_pages,
                selected_ids
            ),
            "latency_ms": round(latency, 2),
            "applied": True
        }

    # --------------------------------------
    # STAGE 1: Candidate retrieval
    # --------------------------------------

    start = perf_counter()

    embedding = generate_embeddings(
        [question]
    )[0]

    hybrid_candidates = hybrid_search(
        question,
        embedding,
        top_k=CANDIDATE_POOL,
        document_ids=selected_ids
    )

    bm25_candidates = keyword_search(
        question,
        top_k=CANDIDATE_POOL,
        document_ids=selected_ids
    )

    fused_candidates = fuse_candidates(
        hybrid_candidates,
        bm25_candidates
    )

    record_stage(
        "fused_candidates",
        fused_candidates,
        start
    )

    # --------------------------------------
    # STAGE 2: Controlled reranking
    # --------------------------------------

    start = perf_counter()

    rerank_candidates = fused_candidates[
        :RERANK_POOL
    ]

    reranked_seeds = rerank_chunks(
        question,
        rerank_candidates,
        top_k=TOP_K
    )

    preserved_seeds = fused_candidates[
        :PRESERVED_SEEDS
    ]

    seeds = merge_chunks(
        reranked_seeds,
        preserved_seeds
    )

    record_stage(
        "preserved_seeds",
        seeds,
        start
    )

    # --------------------------------------
    # STAGE 3: Multi-document retrieval
    # --------------------------------------

    start = perf_counter()

    comparison = (
        len(selected_ids) > 1
        and bool(
            re.search(
                r"\b(compare|comparison|contrast|"
                r"differences|similarities|all|each|"
                r"both|across)\b",
                question,
                re.I
            )
        )
    )

    local_seeds = []

    if comparison:

        for document_id in selected_ids:

            local_hybrid = hybrid_search(
                question,
                embedding,
                top_k=10,
                document_ids=[document_id]
            )

            local_bm25 = keyword_search(
                question,
                top_k=10,
                document_ids=[document_id]
            )

            local_fused = fuse_candidates(
                local_hybrid,
                local_bm25
            )

            local_ranked = rerank_chunks(
                question,
                local_fused[:5],
                top_k=1
            )

            local_seeds.extend(
                merge_chunks(
                    local_ranked,
                    local_fused[:1]
                )
            )

    seeds = merge_chunks(
        seeds,
        local_seeds
    )

    record_stage(
        "comparison_expansion",
        seeds,
        start
    )

    if not seeds:

        raise RuntimeError(
            "No retrieval seeds found."
        )

    # --------------------------------------
    # STAGE 4: Neighbor expansion
    # --------------------------------------

    start = perf_counter()

    expanded = {}

    def add_chunk(chunk):

        document_id = (
            chunk["metadata"]["document_id"]
        )

        if document_id not in allowed_ids:

            raise RuntimeError(
                "Document filter violation."
            )

        key = chunk_key(chunk)

        existing = expanded.get(key)

        if existing is None:

            expanded[key] = chunk

        elif chunk.get(
            "rerank_score", float("-inf")
        ) > existing.get(
            "rerank_score", float("-inf")
        ):

            expanded[key] = chunk

    for chunk in seeds:

        add_chunk(chunk)

        neighbors = get_neighboring_chunks(
            chunk,
            window=NEIGHBOR_WINDOW
        )

        for neighbor in neighbors:

            add_chunk(neighbor)

    record_stage(
        "neighbor_expansion",
        list(expanded.values()),
        start
    )

    # --------------------------------------
    # STAGE 5: Structural retrieval
    # --------------------------------------

    start = perf_counter()

    structural_query = bool(
        re.search(
            r"\bmodules?\b|proposed work",
            question,
            re.I
        )
    )

    if structural_query:

        structure = get_document_structure(
            document_ids=selected_ids
        )

        relevant_ids = (
            selected_ids
            if comparison
            else list(dict.fromkeys(
                chunk["metadata"]["document_id"]
                for chunk in seeds
            ))
        )

        for document_id in relevant_ids:

            local_structure = [
                chunk
                for chunk in structure
                if chunk["metadata"]["document_id"]
                == document_id
            ]

            structural_chunks = rerank_chunks(
                question,
                local_structure,
                top_k=6
            )

            for chunk in structural_chunks:

                add_chunk(chunk)

                for neighbor in get_neighboring_chunks(
                    chunk,
                    window=1
                ):

                    add_chunk(neighbor)

    record_stage(
        "structural_expansion",
        list(expanded.values()),
        start
    )

    # --------------------------------------
    # STAGE 6: Final reranking
    # --------------------------------------

    start = perf_counter()

    expanded_candidates = list(
        expanded.values()
    )

    ranked_chunks = rerank_chunks(
        question,
        expanded_candidates,
        top_k=len(expanded_candidates)
    )

    record_stage(
        "final_reranking",
        ranked_chunks,
        start
    )

    # --------------------------------------
    # STAGE 7: Context selection
    # --------------------------------------

    start = perf_counter()

    context_result = select_context_chunks(
        ranked_chunks,
        token_budget=CONTEXT_BUDGET,
        required_document_ids=(
            selected_ids if comparison else []
        )
    )

    final_chunks = context_result["chunks"]

    context_stats = context_result["stats"]

    record_stage(
        "final_context",
        final_chunks,
        start
    )

    if not final_chunks:

        raise RuntimeError(
            "Final context is empty."
        )

    if context_stats["missing_document_ids"]:

        raise RuntimeError(
            "Required document coverage failed."
        )

    if (
        context_stats["estimated_context_tokens"]
        > CONTEXT_BUDGET
    ):

        raise RuntimeError(
            "Context token budget exceeded."
        )

    latency_ms = sum(
        stage["latency_ms"]
        for stage in stages.values()
    )

    return {
        "comparison_query": comparison,
        "structural_query": structural_query,
        "stages": stages,
        "context_stats": context_stats,
        "retrieval_latency_ms": round(
            latency_ms, 2
        )
    }


# ==========================================
# EXTRACT FINAL METRICS
# ==========================================

def extract_metrics(result):

    final = result["stages"]["final_context"]

    return {
        "recall": final["evidence_recall"],

        "hit": final["hit_rate"],

        "precision": final["evidence_precision"],

        "coverage": final["document_coverage"],

        "context_tokens": result[
            "context_stats"
        ]["estimated_context_tokens"],

        "context_chunks": final["total_chunks"],

        "latency_ms": result[
            "retrieval_latency_ms"
        ],

        "missing_evidence": final[
            "missing_evidence"
        ]
    }


# ==========================================
# EVALUATE BASELINE AND OPTIMIZED
# ==========================================

def evaluate_case(
    case,
    available_ids,
    optimized_first=False
):

    question = case["question"].strip()

    selected_ids = (
        case["document_ids"]
        if case["document_ids"] is not None
        else sorted(available_ids)
    )

    selected_ids = list(
        dict.fromkeys(selected_ids)
    )

    if not selected_ids:

        raise RuntimeError(
            "No selected documents."
        )

    if set(selected_ids) - available_ids:

        raise RuntimeError(
            "Unknown document IDs."
        )

    expected_pages = extract_expected_pages(
        case["expected_evidence"]
    )

    if not expected_pages:

        raise RuntimeError(
            "Expected evidence is empty."
        )

    if {
        document_id
        for document_id, _ in expected_pages
    } - set(selected_ids):

        raise RuntimeError(
            "Expected evidence outside selection."
        )

    pipelines = {
        "baseline": run_production_retrieval,
        "optimized": run_optimized_retrieval
    }

    order = (
        ["optimized", "baseline"]
        if optimized_first
        else ["baseline", "optimized"]
    )

    results = {}

    for name in order:

        results[name] = pipelines[name](
            question,
            selected_ids,
            expected_pages
        )

    baseline = extract_metrics(
        results["baseline"]
    )

    optimized = extract_metrics(
        results["optimized"]
    )

    return {
        "case_id": case["id"],
        "question": question,
        "category": case["category"],
        "selected_document_ids": selected_ids,
        "execution_order": order,

        "baseline": baseline,
        "optimized": optimized,

        "recall_change": round(
            optimized["recall"] -
            baseline["recall"],
            4
        ),

        "latency_change_ms": round(
            optimized["latency_ms"] -
            baseline["latency_ms"],
            2
        ),

        "baseline_details": results["baseline"],
        "optimized_details": results["optimized"]
    }


# ==========================================
# PRINT INDIVIDUAL RESULTS
# ==========================================

def print_case_result(result):

    for name in ["baseline", "optimized"]:

        metrics = result[name]

        print(
            f"  {name:<12} | "
            f"Recall: {metrics['recall']:.4f} | "
            f"Hit: {metrics['hit']:.0f} | "
            f"Coverage: {metrics['coverage']:.4f} | "
            f"Tokens: {metrics['context_tokens']} | "
            f"{metrics['latency_ms']:.2f} ms"
        )

    print(
        f"  Recall change: "
        f"{result['recall_change']:+.4f}"
    )

    print(
        f"  Latency change: "
        f"{result['latency_change_ms']:+.2f} ms"
    )

    print(
        f"  Optimized missing evidence: "
        f"{result['optimized']['missing_evidence']}"
    )

    print("  Optimized stage recall:")

    for name, stage in result[
        "optimized_details"
    ]["stages"].items():

        print(
            f"    {name:<24} | "
            f"Chunks: {stage['total_chunks']:>3} | "
            f"Recall: {stage['evidence_recall']:.4f} | "
            f"{stage['latency_ms']:.2f} ms"
        )


# ==========================================
# BUILD AGGREGATE SUMMARY
# ==========================================

def build_summary(results):

    summary = {}

    for name in ["baseline", "optimized"]:

        metrics = [
            result[name]
            for result in results
        ]

        summary[name] = {
            "evaluated_cases": len(metrics),

            "mean_recall": round(
                mean(
                    item["recall"]
                    for item in metrics
                ), 4
            ),

            "hit_rate": round(
                mean(
                    item["hit"]
                    for item in metrics
                ), 4
            ),

            "mean_precision": round(
                mean(
                    item["precision"]
                    for item in metrics
                ), 4
            ),

            "mean_document_coverage": round(
                mean(
                    item["coverage"]
                    for item in metrics
                ), 4
            ),

            "average_context_tokens": round(
                mean(
                    item["context_tokens"]
                    for item in metrics
                ), 2
            ),

            "average_context_chunks": round(
                mean(
                    item["context_chunks"]
                    for item in metrics
                ), 2
            ),

            "average_latency_ms": round(
                mean(
                    item["latency_ms"]
                    for item in metrics
                ), 2
            )
        }

    return summary


# ==========================================
# SAVE REPORTS
# ==========================================

def save_reports(report):

    report_dir = BASE_DIR / "reports"

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    json_path = (
        report_dir
        / "optimized_retrieval_report.json"
    )

    csv_path = (
        report_dir
        / "optimized_retrieval_report.csv"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    fieldnames = [
        "case_id",
        "question",
        "baseline_recall",
        "optimized_recall",
        "recall_change",
        "baseline_hit",
        "optimized_hit",
        "baseline_coverage",
        "optimized_coverage",
        "baseline_tokens",
        "optimized_tokens",
        "baseline_latency_ms",
        "optimized_latency_ms",
        "latency_change_ms"
    ]

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for result in report["case_results"]:

            baseline = result["baseline"]

            optimized = result["optimized"]

            writer.writerow({
                "case_id": result["case_id"],
                "question": result["question"],

                "baseline_recall": baseline["recall"],
                "optimized_recall": optimized["recall"],

                "recall_change": result["recall_change"],

                "baseline_hit": baseline["hit"],
                "optimized_hit": optimized["hit"],

                "baseline_coverage": baseline["coverage"],
                "optimized_coverage": optimized["coverage"],

                "baseline_tokens": baseline["context_tokens"],
                "optimized_tokens": optimized["context_tokens"],

                "baseline_latency_ms": baseline["latency_ms"],
                "optimized_latency_ms": optimized["latency_ms"],

                "latency_change_ms": result["latency_change_ms"]
            })

    return json_path, csv_path


# ==========================================
# MAIN
# ==========================================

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
        "\n========== OPTIMIZED RETRIEVAL EVALUATION =========="
    )

    print(f"Questions: {len(cases)}")

    print(f"Hybrid candidate pool: {CANDIDATE_POOL}")

    print(f"BM25 candidate pool: {CANDIDATE_POOL}")

    print(f"Initial reranking pool: {RERANK_POOL}")

    print(f"Preserved seeds: {PRESERVED_SEEDS}")

    print(f"Neighbor window: {NEIGHBOR_WINDOW}")

    print(f"Context budget: {CONTEXT_BUDGET}")

    print("Groq API calls: 0")

    # Warm up both pipelines

    print("\nWarming up both pipelines...")

    evaluate_case(
        cases[0],
        available_ids
    )

    print("Warm-up completed.")

    results = []

    start = perf_counter()

    for index, case in enumerate(
        cases,
        start=1
    ):

        print(
            f"\n[{index}/{len(cases)}] "
            f"{case['id']}"
        )

        print(f"Question: {case['question']}")

        result = evaluate_case(
            case,
            available_ids,
            optimized_first=(index % 2 == 0)
        )

        results.append(result)

        print_case_result(result)

    elapsed = perf_counter() - start

    summary = build_summary(results)

    improved = sum(
        result["recall_change"] > 0
        for result in results
    )

    degraded = sum(
        result["recall_change"] < 0
        for result in results
    )

    unchanged = (
        len(results) - improved - degraded
    )

    print(
        "\n========== BASELINE VS OPTIMIZED =========="
    )

    print(
        f"{'Metric':<30}"
        f"{'Baseline':>15}"
        f"{'Optimized':>15}"
    )

    print("-" * 60)

    for key in [
        "mean_recall",
        "hit_rate",
        "mean_precision",
        "mean_document_coverage",
        "average_context_tokens",
        "average_context_chunks",
        "average_latency_ms"
    ]:

        print(
            f"{key:<30}"
            f"{summary['baseline'][key]:>15.4f}"
            f"{summary['optimized'][key]:>15.4f}"
        )

    recall_gain = round(
        summary["optimized"]["mean_recall"]
        - summary["baseline"]["mean_recall"],
        4
    )

    latency_change = round(
        summary["optimized"]["average_latency_ms"]
        - summary["baseline"]["average_latency_ms"],
        2
    )

    print(
        "\n========== OPTIMIZATION TARGETS =========="
    )

    targets = {
        "recall": (
            summary["optimized"]["mean_recall"]
            >= 0.80
        ),

        "hit_rate": (
            summary["optimized"]["hit_rate"]
            >= 0.90
        ),

        "document_coverage": (
            summary["optimized"][
                "mean_document_coverage"
            ] == 1.0
        ),

        "latency": (
            summary["optimized"][
                "average_latency_ms"
            ] <= 6000
        ),

        "context_budget": all(
            result["optimized"]["context_tokens"]
            <= CONTEXT_BUDGET
            for result in results
        )
    }

    for name, passed in targets.items():

        status = "PASS" if passed else "FAIL"

        print(f"{name:<25}: {status}")

    report = {
        "dataset_name": dataset["dataset_name"],
        "dataset_version": dataset["version"],

        "configuration": {
            "candidate_pool": CANDIDATE_POOL,
            "rerank_pool": RERANK_POOL,
            "top_k": TOP_K,
            "preserved_seeds": PRESERVED_SEEDS,
            "neighbor_window": NEIGHBOR_WINDOW,
            "rrf_constant": RRF_CONSTANT,
            "context_budget": CONTEXT_BUDGET
        },

        "evaluated_cases": len(results),

        "summary": summary,

        "improvements": {
            "mean_recall_change": recall_gain,
            "average_latency_change_ms": latency_change,
            "improved_cases": improved,
            "unchanged_cases": unchanged,
            "degraded_cases": degraded
        },

        "targets": targets,

        "groq_api_calls": 0,

        "total_elapsed_seconds": round(
            elapsed, 2
        ),

        "case_results": results
    }

    json_path, csv_path = save_reports(report)

    print("\n========== FINAL SUMMARY ==========")

    print(f"Evaluated questions: {len(results)}")

    print(f"Pipeline evaluations: {len(results) * 2}")

    print(f"Improved cases: {improved}")

    print(f"Unchanged cases: {unchanged}")

    print(f"Degraded cases: {degraded}")

    print(f"Mean recall change: {recall_gain:+.4f}")

    print(
        f"Average latency change: "
        f"{latency_change:+.2f} ms"
    )

    print(
        f"Total evaluation time: "
        f"{elapsed:.2f} seconds"
    )

    print("Groq API calls: 0")

    print(f"\nJSON report: {json_path}")

    print(f"CSV report: {csv_path}")

    print(
        "\nOptimized retrieval evaluation "
        "completed successfully."
    )


if __name__ == "__main__":

    main()
