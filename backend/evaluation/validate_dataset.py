
import json
from pathlib import Path
from collections import Counter

from app.services.vector_store import collection


DATASET_PATH = Path(__file__).resolve().parent / "dataset.json"


def load_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def get_indexed_documents():

    result = collection.get(
        include=["metadatas"]
    )

    documents = {}

    for metadata in result["metadatas"]:

        document_id = metadata["document_id"]

        if document_id not in documents:

            documents[document_id] = {
                "filename": metadata["filename"],
                "pages": set()
            }

        documents[document_id]["pages"].add(
            metadata["page_number"]
        )

    return documents


def validate_dataset():

    dataset = load_dataset()

    cases = dataset["cases"]

    indexed_documents = get_indexed_documents()

    errors = []
    passed = 0
    seen_ids = set()

    required_fields = {
        "id",
        "category",
        "question",
        "document_ids",
        "expected_facts",
        "expected_evidence",
        "should_abstain"
    }

    print("\n========== DATASET VALIDATION ==========")

    print(f"Dataset: {dataset['dataset_name']}")
    print(f"Version: {dataset['version']}")
    print(f"Total cases: {len(cases)}")
    print(f"Indexed documents: {len(indexed_documents)}")

    print("\n---------- INDEXED DOCUMENTS ----------")

    for document_id, document in indexed_documents.items():

        print(f"\nFilename: {document['filename']}")
        print(f"Document ID: {document_id}")
        print(f"Indexed pages: {len(document['pages'])}")

    print("\n---------- VALIDATING CASES ----------")

    for case in cases:

        case_errors = []

        case_id = case.get("id", "UNKNOWN")

        missing_fields = required_fields - set(case.keys())

        if missing_fields:

            errors.append(
                f"{case_id}: Missing fields {missing_fields}"
            )

            print(f"[FAIL] {case_id}")
            continue

        if case_id in seen_ids:

            case_errors.append("Duplicate case ID")

        seen_ids.add(case_id)

        if not isinstance(case["question"], str) or not case["question"].strip():

            case_errors.append("Empty or invalid question")

        if not isinstance(case["should_abstain"], bool):

            case_errors.append("Invalid should_abstain value")

        selected_ids = case["document_ids"]

        if selected_ids is not None:

            if not isinstance(selected_ids, list) or not selected_ids:

                case_errors.append("Invalid document selection")
                selected_ids = []

            for document_id in selected_ids:

                if document_id not in indexed_documents:

                    case_errors.append(
                        f"Unknown document ID: {document_id}"
                    )

        if case["should_abstain"]:

            if case["expected_facts"]:

                case_errors.append(
                    "Abstention case contains expected facts"
                )

            if case["expected_evidence"]:

                case_errors.append(
                    "Abstention case contains expected evidence"
                )

        else:

            if not case["expected_facts"]:

                case_errors.append("Missing expected facts")

            if not case["expected_evidence"]:

                case_errors.append("Missing expected evidence")

        for evidence in case["expected_evidence"]:

            document_id = evidence["document_id"]

            if document_id not in indexed_documents:

                case_errors.append(
                    f"Unknown evidence document: {document_id}"
                )

                continue

            if selected_ids is not None and document_id not in selected_ids:

                case_errors.append(
                    "Evidence belongs to an unselected document"
                )

            available_pages = indexed_documents[document_id]["pages"]

            for page in evidence["pages"]:

                if page not in available_pages:

                    case_errors.append(
                        f"Page {page} not indexed in {document_id}"
                    )

        if case_errors:

            print(f"[FAIL] {case_id}")

            for error in case_errors:

                errors.append(f"{case_id}: {error}")
                print(f"       {error}")

        else:

            passed += 1

            print(
                f"[PASS] {case_id} | "
                f"{case['category']}"
            )

    print("\n---------- CATEGORY DISTRIBUTION ----------")

    categories = Counter(
        case["category"]
        for case in cases
        if "category" in case
    )

    for category, count in categories.items():

        print(f"{category}: {count}")

    abstention_cases = sum(
        case.get("should_abstain") is True
        for case in cases
    )

    print("\n========== FINAL SUMMARY ==========")

    print(f"Total cases: {len(cases)}")
    print(f"Passed: {passed}")
    print(f"Failed: {len(cases) - passed}")
    print(f"Answerable cases: {len(cases) - abstention_cases}")
    print(f"Abstention cases: {abstention_cases}")

    if errors:

        print("\nDataset validation failed.")

        raise SystemExit(1)

    print("\nAll dataset validation checks passed.")

    print("===================================\n")


if __name__ == "__main__":

    validate_dataset()
