
import json

from app.services.grounding_service import (
    evaluate_claim,
    validate_grounding
)


evidence = (
    "The application uses MongoDB to store "
    "student assessment results."
)


test_cases = [
    {
        "name": "Supported claim",
        "claim": (
            "MongoDB stores student assessment results."
        ),
        "expected": "supported"
    },
    {
        "name": "Missing evidence",
        "claim": (
            "The application uses AES-256 encryption."
        ),
        "expected": "insufficient_evidence"
    },
    {
        "name": "Contradicted claim",
        "claim": (
            "The application does not use MongoDB."
        ),
        "expected": "contradicted"
    }
]


passed = 0

print("\n========== NLI MODEL TEST ==========\n")

for test in test_cases:

    result = evaluate_claim(
        test["claim"],
        evidence
    )

    success = (
        result["status"] == test["expected"]
    )

    if success:
        passed += 1

    print(f"Test: {test['name']}")
    print(f"Claim: {test['claim']}")
    print(f"Expected: {test['expected']}")
    print(f"Actual: {result['status']}")

    print(
        json.dumps(
            result,
            indent=2
        )
    )

    print(
        "Result:",
        "PASS" if success else "REVIEW"
    )

    print("-" * 50)


print(
    f"\nPassed: {passed}/{len(test_cases)}"
)


# Complete grounding report test

print("\n========== GROUNDING REPORT TEST ==========\n")

source_evidence = {
    1: (
        "The application uses MongoDB to store "
        "student assessment results."
    ),
    2: (
        "The frontend is developed using React."
    )
}


answer = """
MongoDB stores student assessment results. [Source 1]

The frontend uses React. [Source 2]

The application uses AES-256 encryption. [Source 1]

The application does not use MongoDB. [Source 1]

The system is deployed on AWS.
"""


report = validate_grounding(
    answer,
    source_evidence
)


print(
    json.dumps(
        report,
        indent=2
    )
)


assert report["total_claims"] == 5

assert report["uncited_claims"] == 1

print("\nGrounding report structure test passed.")
