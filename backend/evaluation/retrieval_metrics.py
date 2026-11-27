
def extract_retrieved_pages(chunks):
    """
    Convert retrieved chunks into unique document-page
    pairs while preserving retrieval order.
    """

    pages = []
    seen = set()

    for chunk in chunks:

        metadata = chunk["metadata"]

        page_key = (
            metadata["document_id"],
            metadata["page_number"]
        )

        if page_key not in seen:

            seen.add(page_key)
            pages.append(page_key)

    return pages


def extract_expected_pages(expected_evidence):
    """
    Convert expected evidence into a set of
    relevant document-page pairs.
    """

    pages = set()

    for evidence in expected_evidence:

        document_id = evidence["document_id"]

        for page in evidence["pages"]:

            pages.add((document_id, page))

    return pages


def calculate_retrieval_metrics(
    retrieved_pages,
    expected_pages,
    k=5
):
    """
    Calculate page-level retrieval metrics.
    """

    if k < 1:
        raise ValueError("k must be at least 1")

    # Remove duplicate pages
    retrieved_pages = list(
        dict.fromkeys(retrieved_pages)
    )

    expected_pages = set(expected_pages)

    top_k_pages = retrieved_pages[:k]

    # Abstention cases have no labelled relevant pages
    if not expected_pages:

        return {
            "k": k,
            "retrieved_pages": len(top_k_pages),
            "expected_pages": 0,
            "relevant_pages_retrieved": 0,
            "hit_rate": None,
            "precision": None,
            "recall": None,
            "reciprocal_rank": None
        }

    relevant_pages = (
        set(top_k_pages) & expected_pages
    )

    relevant_count = len(relevant_pages)

    hit_rate = 1.0 if relevant_count > 0 else 0.0

    precision = relevant_count / k

    recall = relevant_count / len(expected_pages)

    reciprocal_rank = 0.0

    for rank, page in enumerate(top_k_pages, start=1):

        if page in expected_pages:

            reciprocal_rank = 1 / rank

            break

    return {
        "k": k,
        "retrieved_pages": len(top_k_pages),
        "expected_pages": len(expected_pages),
        "relevant_pages_retrieved": relevant_count,
        "hit_rate": round(hit_rate, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "reciprocal_rank": round(reciprocal_rank, 4)
    }


def aggregate_retrieval_metrics(results):
    """
    Calculate average metrics across answerable cases.
    """

    valid_results = [
        result
        for result in results
        if result["hit_rate"] is not None
    ]

    if not valid_results:

        return {
            "evaluated_cases": 0,
            "hit_rate": None,
            "mean_precision": None,
            "mean_recall": None,
            "mrr": None
        }

    count = len(valid_results)

    return {
        "evaluated_cases": count,

        "hit_rate": round(
            sum(
                result["hit_rate"]
                for result in valid_results
            ) / count,
            4
        ),

        "mean_precision": round(
            sum(
                result["precision"]
                for result in valid_results
            ) / count,
            4
        ),

        "mean_recall": round(
            sum(
                result["recall"]
                for result in valid_results
            ) / count,
            4
        ),

        "mrr": round(
            sum(
                result["reciprocal_rank"]
                for result in valid_results
            ) / count,
            4
        )
    }
