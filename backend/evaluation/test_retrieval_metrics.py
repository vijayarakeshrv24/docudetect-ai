
from evaluation.retrieval_metrics import (
    extract_retrieved_pages,
    extract_expected_pages,
    calculate_retrieval_metrics,
    aggregate_retrieval_metrics
)


DOC_A = "document_a"
DOC_B = "document_b"


def run_tests():

    print("\n========== RETRIEVAL METRIC TESTS ==========")

    passed = 0

    # TEST 1: Perfect retrieval

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_A, 22),
            (DOC_A, 23),
            (DOC_A, 24)
        ],
        expected_pages={
            (DOC_A, 22),
            (DOC_A, 23),
            (DOC_A, 24)
        },
        k=3
    )

    assert result["hit_rate"] == 1.0
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["reciprocal_rank"] == 1.0

    passed += 1
    print("[PASS] Test 1: Perfect retrieval")

    # TEST 2: Partial retrieval

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_A, 19),
            (DOC_A, 23),
            (DOC_A, 22),
            (DOC_A, 31),
            (DOC_A, 35)
        ],
        expected_pages={
            (DOC_A, 22),
            (DOC_A, 23),
            (DOC_A, 24)
        },
        k=5
    )

    assert result["hit_rate"] == 1.0
    assert result["precision"] == 0.4
    assert result["recall"] == 0.6667
    assert result["reciprocal_rank"] == 0.5

    passed += 1
    print("[PASS] Test 2: Partial retrieval")

    # TEST 3: No relevant results

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_A, 10),
            (DOC_A, 11)
        ],
        expected_pages={
            (DOC_A, 23)
        },
        k=2
    )

    assert result["hit_rate"] == 0.0
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["reciprocal_rank"] == 0.0

    passed += 1
    print("[PASS] Test 3: No relevant results")

    # TEST 4: Duplicate pages

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_A, 23),
            (DOC_A, 23),
            (DOC_A, 23),
            (DOC_A, 24)
        ],
        expected_pages={
            (DOC_A, 23),
            (DOC_A, 24)
        },
        k=2
    )

    assert result["retrieved_pages"] == 2
    assert result["relevant_pages_retrieved"] == 2
    assert result["recall"] == 1.0

    passed += 1
    print("[PASS] Test 4: Duplicate pages")

    # TEST 5: Cross-document identity

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_B, 23),
            (DOC_A, 23)
        ],
        expected_pages={
            (DOC_A, 23)
        },
        k=2
    )

    assert result["precision"] == 0.5
    assert result["recall"] == 1.0
    assert result["reciprocal_rank"] == 0.5

    passed += 1
    print("[PASS] Test 5: Cross-document identity")

    # TEST 6: Abstention case

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_A, 10)
        ],
        expected_pages=set(),
        k=5
    )

    assert result["hit_rate"] is None
    assert result["precision"] is None
    assert result["recall"] is None
    assert result["reciprocal_rank"] is None

    passed += 1
    print("[PASS] Test 6: Abstention case")

    # TEST 7: Empty retrieval

    result = calculate_retrieval_metrics(
        retrieved_pages=[],
        expected_pages={
            (DOC_A, 23)
        },
        k=5
    )

    assert result["retrieved_pages"] == 0
    assert result["hit_rate"] == 0.0
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0

    passed += 1
    print("[PASS] Test 7: Empty retrieval")

    # TEST 8: Top-K boundary

    result = calculate_retrieval_metrics(
        retrieved_pages=[
            (DOC_A, 10),
            (DOC_A, 11),
            (DOC_A, 23)
        ],
        expected_pages={
            (DOC_A, 23)
        },
        k=2
    )

    assert result["hit_rate"] == 0.0
    assert result["recall"] == 0.0

    passed += 1
    print("[PASS] Test 8: Top-K boundary")

    # TEST 9: Metadata extraction

    chunks = [
        {
            "metadata": {
                "document_id": DOC_A,
                "page_number": 23
            }
        },
        {
            "metadata": {
                "document_id": DOC_A,
                "page_number": 23
            }
        },
        {
            "metadata": {
                "document_id": DOC_B,
                "page_number": 23
            }
        }
    ]

    pages = extract_retrieved_pages(chunks)

    assert pages == [
        (DOC_A, 23),
        (DOC_B, 23)
    ]

    expected = extract_expected_pages([
        {
            "document_id": DOC_A,
            "pages": [23, 24]
        }
    ])

    assert expected == {
        (DOC_A, 23),
        (DOC_A, 24)
    }

    passed += 1
    print("[PASS] Test 9: Metadata extraction")

    # TEST 10: Aggregate metrics

    results = [
        calculate_retrieval_metrics(
            [(DOC_A, 23)],
            {(DOC_A, 23)},
            k=1
        ),
        calculate_retrieval_metrics(
            [(DOC_A, 10)],
            {(DOC_A, 23)},
            k=1
        ),
        calculate_retrieval_metrics(
            [],
            set(),
            k=1
        )
    ]

    summary = aggregate_retrieval_metrics(results)

    assert summary["evaluated_cases"] == 2
    assert summary["hit_rate"] == 0.5
    assert summary["mean_precision"] == 0.5
    assert summary["mean_recall"] == 0.5
    assert summary["mrr"] == 0.5

    passed += 1
    print("[PASS] Test 10: Aggregate metrics")

    # TEST 11: Fewer than K retrieved pages

    result = calculate_retrieval_metrics(
        retrieved_pages=[(DOC_A, 23)],
        expected_pages={(DOC_A, 23)},
        k=5
    )

    assert result["precision"] == 0.2
    assert result["recall"] == 1.0

    passed += 1
    print("[PASS] Test 11: Fewer than K results")

    print("\n========== FINAL SUMMARY ==========")

    print("Total tests: 11")
    print(f"Passed: {passed}")
    print(f"Failed: {11 - passed}")

    print("\nAll retrieval metric tests passed.")


if __name__ == "__main__":

    run_tests()
