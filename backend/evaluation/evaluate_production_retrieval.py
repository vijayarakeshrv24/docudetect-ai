
import re
import json
import csv

from pathlib import Path
from time import perf_counter
from statistics import mean
from datetime import datetime, timezone

from app.services.embedding_service import (
    generate_embeddings
)

from app.services.vector_store import (
    hybrid_search,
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
    extract_expected_pages,
    extract_retrieved_pages
)


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "dataset.json"

REPORT_DIR = BASE_DIR / "reports"

TOP_K = 5

CONTEXT_BUDGET = DEFAULT_CONTEXT_BUDGET

STAGES = [
    "initial_hybrid",
    "comparison_seeds",
    "combined_seeds",
    "neighbor_expansion",
    "structural_expansion",
    "final_reranking",
    "final_context"
]


# ==========================================
# EVALUATE INDIVIDUAL RETRIEVAL STAGE
# ==========================================

def evaluate_stage(
    chunks,
    expected_pages,
    selected_ids
):

    unique_chunks = {
        chunk_key(chunk): chunk
        for chunk in chunks
    }

    pages = set(
        extract_retrieved_pages(
            list(unique_chunks.values())
        )
    )

    expected_pages = set(expected_pages)

    matched_pages = pages & expected_pages

    missing_pages = expected_pages - pages

    covered_ids = {
        document_id
        for document_id, _ in pages
    }

    unexpected_ids = (
        covered_ids - set(selected_ids)
    )

    if unexpected_ids:

        raise RuntimeError(
            f"Document filter violation: "
            f"{unexpected_ids}"
        )

    evidence_recall = (
        len(matched_pages) / len(expected_pages)
        if expected_pages
        else None
    )

    evidence_precision = (
        len(matched_pages) / len(pages)
        if pages
        else 0.0
    )

    document_coverage = (
        len(covered_ids) / len(selected_ids)
        if selected_ids
        else 0.0
    )

    return {
        "total_chunks": len(unique_chunks),
        "unique_pages": len(pages),

        "expected_pages": len(expected_pages),

        "matched_pages": len(matched_pages),

        "hit_rate": float(bool(matched_pages)),

        "evidence_recall": (
            round(evidence_recall, 4)
            if evidence_recall is not None
            else None
        ),

        "evidence_precision": round(
            evidence_precision, 4
        ),

        "document_coverage": round(
            document_coverage, 4
        ),

        "covered_document_ids": sorted(
            covered_ids
        ),

        "matched_evidence": [
            {
                "document_id": document_id,
                "page_number": page
            }
            for document_id, page
            in sorted(matched_pages)
        ],

        "missing_evidence": [
            {
                "document_id": document_id,
                "page_number": page
            }
            for document_id, page
            in sorted(missing_pages)
        ],

        "retrieved_evidence": [
            {
                "document_id": document_id,
                "page_number": page
            }
            for document_id, page
            in sorted(pages)
        ]
    }


# ==========================================
# PRODUCTION RETRIEVAL PIPELINE
# ==========================================

def run_production_retrieval(
    question,
    selected_ids,
    expected_pages
):

    stages = {}

    allowed_ids = set(selected_ids)

    total_start = perf_counter()

    def record_stage(
        name,
        chunks,
        start,
        applied=True
    ):

        latency_ms = (
            perf_counter() - start
        ) * 1000

        stages[name] = {
            **evaluate_stage(
                chunks,
                expected_pages,
                selected_ids
            ),
            "latency_ms": round(
                latency_ms, 2
            ),
            "applied": applied
        }

    # --------------------------------------
    # STAGE 1: Initial hybrid retrieval
    # --------------------------------------

    start = perf_counter()

    question_embedding = generate_embeddings(
        [question]
    )[0]

    candidates = hybrid_search(
        question,
        question_embedding,
        top_k=max(10, TOP_K * 2),
        document_ids=selected_ids
    )

    record_stage(
        "initial_hybrid",
        candidates,
        start
    )

    # --------------------------------------
    # Detect comparison questions
    # --------------------------------------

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

    seeds = []

    # --------------------------------------
    # STAGE 2: Document-specific retrieval
    # --------------------------------------

    start = perf_counter()

    if comparison:

        for document_id in selected_ids:

            local = hybrid_search(
                question,
                question_embedding,
                top_k=5,
                document_ids=[document_id]
            )

            if local:

                seeds.extend(
                    rerank_chunks(
                        question,
                        local,
                        top_k=1
                    )
                )

    record_stage(
        "comparison_seeds",
        seeds,
        start,
        applied=comparison
    )

    # --------------------------------------
    # STAGE 3: Global seed reranking
    # --------------------------------------

    start = perf_counter()

    if candidates:

        seeds.extend(
            rerank_chunks(
                question,
                candidates,
                top_k=TOP_K
            )
        )

    record_stage(
        "combined_seeds",
        seeds,
        start
    )

    if not seeds:

        raise RuntimeError(
            "No matching document chunks found."
        )

    # --------------------------------------
    # STAGE 4: Neighboring chunk expansion
    # --------------------------------------

    start = perf_counter()

    expanded = {}

    def add_chunk(chunk):

        document_id = (
            chunk["metadata"]["document_id"]
        )

        if document_id not in allowed_ids:

            raise RuntimeError(
                "Unexpected document in expansion."
            )

        key = chunk_key(chunk)

        existing = expanded.get(key)

        if existing is None:

            expanded[key] = chunk

        elif chunk.get(
            "rerank_score",
            float("-inf")
        ) > existing.get(
            "rerank_score",
            float("-inf")
        ):

            expanded[key] = chunk

    for chunk in seeds:

        add_chunk(chunk)

        for neighbor in get_neighboring_chunks(
            chunk,
            window=2
        ):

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
            else list(
                dict.fromkeys(
                    chunk["metadata"]["document_id"]
                    for chunk in seeds
                )
            )
        )

        for document_id in relevant_ids:

            local = [
                chunk
                for chunk in structure
                if chunk["metadata"]["document_id"]
                == document_id
            ]

            if local:

                structural_chunks = rerank_chunks(
                    question,
                    local,
                    top_k=min(6, len(local))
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
        start,
        applied=structural_query
    )

    # --------------------------------------
    # STAGE 6: Rerank expanded candidates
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
    # STAGE 7: Context budget management
    # --------------------------------------

    start = perf_counter()

    required_ids = (
        selected_ids if comparison else []
    )

    context_result = select_context_chunks(
        ranked_chunks,
        token_budget=CONTEXT_BUDGET,
        required_document_ids=required_ids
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
            "No evidence fits within context budget."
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

    retrieval_latency_ms = sum(
        stage["latency_ms"]
        for stage in stages.values()
    )

    wall_time_ms = (
        perf_counter() - total_start
    ) * 1000

    return {
        "comparison_query": comparison,
        "structural_query": structural_query,
        "stages": stages,
        "context_stats": context_stats,
        "retrieval_latency_ms": round(
            retrieval_latency_ms, 2
        ),
        "evaluation_wall_time_ms": round(
            wall_time_ms, 2
        )
    }


# ==========================================
# EVALUATE DATASET CASE
# ==========================================

def evaluate_case(case, available_ids):

    selected_ids = case["document_ids"]

    if selected_ids is None:

        selected_ids = sorted(available_ids)

    selected_ids = list(
        dict.fromkeys(selected_ids)
    )

    if not selected_ids:

        raise RuntimeError(
            f"No selected documents: {case['id']}"
        )

    if set(selected_ids) - available_ids:

        raise RuntimeError(
            f"Invalid document IDs: {case['id']}"
        )

    expected_pages = set(
        extract_expected_pages(
            case["expected_evidence"]
        )
    )

    if not expected_pages:

        raise RuntimeError(
            f"No expected evidence: {case['id']}"
        )

    if {
        document_id
        for document_id, _ in expected_pages
    } - set(selected_ids):

        raise RuntimeError(
            f"Expected evidence outside selection: "
            f"{case['id']}"
        )

    result = run_production_retrieval(
        case["question"].strip(),
        selected_ids,
        expected_pages
    )

    return {
        "case_id": case["id"],
        "category": case["category"],
        "question": case["question"],
        "selected_document_ids": selected_ids,
        **result
    }


# ==========================================
# PRINT CASE RESULTS
# ==========================================

def print_case_result(result):

    for name, stage in result["stages"].items():

        if not stage["applied"]:

            print(
                f"  {name:<24} | Not applicable"
            )

            continue

        print(
            f"  {name:<24} | "
            f"Chunks: {stage['total_chunks']:>3} | "
            f"Recall: {stage['evidence_recall']:.4f} | "
            f"Coverage: {stage['document_coverage']:.4f} | "
            f"{stage['latency_ms']:.2f} ms"
        )

    stats = result["context_stats"]

    print(
        f"  Context tokens: "
        f"{stats['estimated_context_tokens']}"
        f"/{CONTEXT_BUDGET}"
    )

    print(
        f"  Retrieval latency: "
        f"{result['retrieval_latency_ms']:.2f} ms"
    )

    print(
        f"  Missing evidence: "
        f"{result['stages']['final_context']['missing_evidence']}"
    )


# ==========================================
# AGGREGATE RESULTS
# ==========================================

def build_summary(results):

    summary = {}

    for name in STAGES:

        stages = [
            result["stages"][name]
            for result in results
            if result["stages"][name]["applied"]
        ]

        if not stages:

            continue

        summary[name] = {
            "evaluated_cases": len(stages),

            "hit_rate": round(
                mean(
                    stage["hit_rate"]
                    for stage in stages
                ), 4
            ),

            "mean_recall": round(
                mean(
                    stage["evidence_recall"]
                    for stage in stages
                ), 4
            ),

            "mean_precision": round(
                mean(
                    stage["evidence_precision"]
                    for stage in stages
                ), 4
            ),

            "mean_document_coverage": round(
                mean(
                    stage["document_coverage"]
                    for stage in stages
                ), 4
            ),

            "average_chunks": round(
                mean(
                    stage["total_chunks"]
                    for stage in stages
                ), 2
            ),

            "average_latency_ms": round(
                mean(
                    stage["latency_ms"]
                    for stage in stages
                ), 2
            )
        }

    return summary


# ==========================================
# MEASURE PAIRED STAGE IMPROVEMENTS
# ==========================================

def build_improvements(results):

    transitions = [
        ("initial_hybrid", "combined_seeds"),
        ("combined_seeds", "neighbor_expansion"),
        ("neighbor_expansion", "structural_expansion"),
        ("structural_expansion", "final_reranking"),
        ("final_reranking", "final_context"),
        ("initial_hybrid", "final_context")
    ]

    improvements = []

    for before, after in transitions:

        applicable = [
            result
            for result in results
            if result["stages"][after]["applied"]
        ]

        if not applicable:

            continue

        differences = [
            result["stages"][after]["evidence_recall"]
            - result["stages"][before]["evidence_recall"]
            for result in applicable
        ]

        improvements.append({
            "from_stage": before,
            "to_stage": after,
            "evaluated_cases": len(applicable),

            "mean_recall_change": round(
                mean(differences), 4
            ),

            "improved_cases": sum(
                value > 0
                for value in differences
            ),

            "unchanged_cases": sum(
                value == 0
                for value in differences
            ),

            "degraded_cases": sum(
                value < 0
                for value in differences
            )
        })

    return improvements


# ==========================================
# SAVE REPORTS
# ==========================================

def save_reports(report):

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    json_path = (
        REPORT_DIR
        / "production_retrieval_report.json"
    )

    csv_path = (
        REPORT_DIR
        / "production_retrieval_report.csv"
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
        "stage",
        "evaluated_cases",
        "hit_rate",
        "mean_recall",
        "mean_precision",
        "mean_document_coverage",
        "average_chunks",
        "average_latency_ms"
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

        for name, metrics in report["summary"].items():

            writer.writerow({
                "stage": name,
                **metrics
            })

    return json_path, csv_path


# ==========================================
# MAIN EVALUATION RUNNER
# ==========================================

def main():

    with open(
        DATASET_PATH,
        "r",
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
        "\n========== PRODUCTION RETRIEVAL EVALUATION =========="
    )

    print(f"Dataset: {dataset['dataset_name']}")
    print(f"Answerable cases: {len(cases)}")
    print(f"Production top_k: {TOP_K}")
    print(f"Context budget: {CONTEXT_BUDGET}")
    print("Groq API calls: 0")

    print("\nWarming up retrieval pipeline...")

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

        print(
            f"Question: {case['question']}"
        )

        result = evaluate_case(
            case,
            available_ids
        )

        results.append(result)

        print_case_result(result)

    elapsed_seconds = (
        perf_counter() - start
    )

    summary = build_summary(results)

    improvements = build_improvements(
        results
    )

    print(
        "\n========== STAGE COMPARISON =========="
    )

    print(
        f"{'Stage':<24}"
        f"{'Cases':>7}"
        f"{'Hit Rate':>12}"
        f"{'Recall':>12}"
        f"{'Precision':>12}"
        f"{'Coverage':>12}"
    )

    print("-" * 79)

    for name, metrics in summary.items():

        print(
            f"{name:<24}"
            f"{metrics['evaluated_cases']:>7}"
            f"{metrics['hit_rate']:>12.4f}"
            f"{metrics['mean_recall']:>12.4f}"
            f"{metrics['mean_precision']:>12.4f}"
            f"{metrics['mean_document_coverage']:>12.4f}"
        )

    print(
        "\n========== STAGE IMPROVEMENTS =========="
    )

    for item in improvements:

        print(
            f"{item['from_stage']} -> "
            f"{item['to_stage']} | "
            f"Cases: {item['evaluated_cases']} | "
            f"Recall change: "
            f"{item['mean_recall_change']:+.4f} | "
            f"Improved: {item['improved_cases']} | "
            f"Degraded: {item['degraded_cases']}"
        )

    average_latency = round(
        mean(
            result["retrieval_latency_ms"]
            for result in results
        ), 2
    )

    average_tokens = round(
        mean(
            result["context_stats"][
                "estimated_context_tokens"
            ]
            for result in results
        ), 2
    )

    report = {
        "dataset_name": dataset["dataset_name"],
        "dataset_version": dataset["version"],

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "configuration": {
            "top_k": TOP_K,
            "context_budget": CONTEXT_BUDGET,
            "neighbor_window": 2,
            "structural_neighbor_window": 1,
            "groq_api_calls": 0,
            "warmup_excluded": True,
            "evaluation_level": "unique_document_pages"
        },

        "evaluated_cases": len(results),
        "average_retrieval_latency_ms": average_latency,
        "average_context_tokens": average_tokens,

        "total_elapsed_seconds": round(
            elapsed_seconds, 2
        ),

        "summary": summary,
        "stage_improvements": improvements,
        "case_results": results
    }

    json_path, csv_path = save_reports(report)

    print("\n========== FINAL SUMMARY ==========")

    print(f"Evaluated cases: {len(results)}")

    print(
        f"Initial hybrid recall: "
        f"{summary['initial_hybrid']['mean_recall']:.4f}"
    )

    print(
        f"Final context recall: "
        f"{summary['final_context']['mean_recall']:.4f}"
    )

    print(
        f"Final context hit rate: "
        f"{summary['final_context']['hit_rate']:.4f}"
    )

    print(
        f"Average context tokens: "
        f"{average_tokens}"
    )

    print(
        f"Average retrieval latency: "
        f"{average_latency} ms"
    )

    print(
        f"Total evaluation time: "
        f"{elapsed_seconds:.2f} seconds"
    )

    print("Groq API calls: 0")

    print(f"\nJSON report: {json_path}")
    print(f"CSV report: {csv_path}")

    print(
        "\nProduction retrieval evaluation "
        "completed successfully."
    )


if __name__ == "__main__":

    main()
