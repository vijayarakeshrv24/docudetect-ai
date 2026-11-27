
import json

from app.services.vector_store import collection

from app.services.evidence_selector import (
    generate_evidence_passages,
    select_evidence
)

from app.services.grounding_service import (
    evaluate_claim
)


document_id = "1bbb9f68-91c3-4bd5-b22d-5b29e9965077"

chunk_id = 37

result = collection.get(
    ids=[f"{document_id}_{chunk_id}"],
    include=["documents", "metadatas"]
)

if not result["ids"]:
    raise RuntimeError("Chunk not found.")

evidence = result["documents"][0]

claims = [
    {
        "claim": (
            "Airtable is used to store logs, "
            "analytics and user interactions."
        ),
        "expected": "supported"
    },
    {
        "claim": (
            "Twilio API handles voice calls "
            "and telephony integration."
        ),
        "expected": "supported"
    },
    {
        "claim": (
            "Vercel is used for hosting "
            "and CI/CD."
        ),
        "expected": "supported"
    },
    {
        "claim": (
            "React Hooks manage session "
            "and user state."
        ),
        "expected": "supported"
    },
    {
        "claim": (
            "MongoDB is used to store logs, "
            "analytics and user interactions."
        ),
        "expected": "not_supported"
    },
    {
        "claim": (
            "Airtable encrypts all records "
            "using AES-256."
        ),
        "expected": "not_supported"
    },
    {
        "claim": (
            "The system does not use "
            "the Twilio API."
        ),
        "expected": "contradicted"
    }
]


print("\n========== EVIDENCE SELECTOR TEST ==========")

passages = generate_evidence_passages(evidence)

print(f"Original words: {len(evidence.split())}")
print(f"Candidate passages: {len(passages)}")

normalized_evidence = " ".join(evidence.split())

passed = 0

for index, test in enumerate(claims, start=1):

    claim = test["claim"]

    print("\n" + "=" * 70)

    print(f"TEST {index}")
    print(f"Claim: {claim}")
    print(f"Expected: {test['expected']}")

    baseline = evaluate_claim(
        claim,
        evidence
    )

    print("\nFULL CHUNK RESULT:")

    print(json.dumps(
        baseline,
        indent=2
    ))

    selected = select_evidence(
        claim,
        evidence,
        top_k=3
    )

    evaluations = [baseline]

    for rank, passage in enumerate(
        selected,
        start=1
    ):

        focused = passage["evidence"]

        # Verify that evidence was not invented

        assert (
            " ".join(focused.split())
            in normalized_evidence
        ), "Selected passage is not in original evidence."

        print(f"\nPASSAGE {rank}")

        print(focused)

        print(
            "Ranking relevance:",
            passage["relevance_score"]
        )

        evaluation = evaluate_claim(
            claim,
            focused
        )

        evaluations.append(evaluation)

        print(json.dumps(
            evaluation,
            indent=2
        ))

    has_support = any(
        item["status"] == "supported"
        for item in evaluations
    )

    has_contradiction = any(
        item["status"] == "contradicted"
        for item in evaluations
    )

    if has_support and has_contradiction:
        status = "conflicting_evidence"

    elif has_contradiction:
        status = "contradicted"

    elif has_support:
        status = "supported"

    else:
        status = "insufficient_evidence"

    expected = test["expected"]

    if expected == "not_supported":

        success = status in {
            "insufficient_evidence",
            "contradicted"
        }

    else:

        success = status == expected

    if success:
        passed += 1

    print(f"\nFinal status: {status}")

    print(
        "TEST RESULT:",
        "PASSED" if success else "FAILED"
    )


print("\n========== FINAL SUMMARY ==========")

print(f"Passed: {passed}/{len(claims)}")
print(f"Failed: {len(claims) - passed}")

print("\nEVIDENCE SELECTOR TEST COMPLETED")
