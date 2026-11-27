
import json

from app.services.vector_store import collection

from app.services.grounding_service import (
    validate_grounding,
    normalize_verification_claim,
    aggregate_status
)


# ==========================================
# STEP 1: RETRIEVE REAL DOCUMENT EVIDENCE
# ==========================================

document_id = "1bbb9f68-91c3-4bd5-b22d-5b29e9965077"

result = collection.get(
    ids=[f"{document_id}_37"],
    include=["documents"]
)

if not result["ids"]:
    raise RuntimeError("Evidence chunk not found.")

source_evidence = {
    1: result["documents"][0]
}


# ==========================================
# STEP 2: CREATE TEST ANSWER
# ==========================================

answer = """
Airtable is used to store logs, analytics and user interactions. [Source 1]

Twilio API handles voice calls and telephony integration. [Source 1]

Vercel is used for hosting and CI/CD. [Source 1]

React Hooks manage session and user state. [Source 1]

MongoDB is used to store logs, analytics and user interactions. [Source 1]

Airtable encrypts all records using AES-256. [Source 1]

The system does not use the Twilio API. [Source 1]
"""


# ==========================================
# STEP 3: RUN INTEGRATED GROUNDING
# ==========================================

print("\n========== GROUNDING INTEGRATION ==========")

report = validate_grounding(
    answer,
    source_evidence
)

print(json.dumps(
    report,
    indent=2
))


# ==========================================
# STEP 4: VERIFY EXPECTED RESULTS
# ==========================================

expected_statuses = [
    "supported",
    "supported",
    "supported",
    "supported",
    "insufficient_evidence",
    "insufficient_evidence",
    "contradicted"
]

assert report["total_claims"] == 7

passed = 0

print("\n========== CLAIM RESULTS ==========")

for index, (detail, expected) in enumerate(
    zip(
        report["claim_details"],
        expected_statuses
    ),
    start=1
):

    actual = detail["status"]

    success = actual == expected

    if success:
        passed += 1

    print(f"\nTest {index}")
    print(f"Claim: {detail['claim']}")
    print(f"Expected: {expected}")
    print(f"Actual: {actual}")
    print(
        "Result:",
        "PASSED" if success else "FAILED"
    )


# ==========================================
# STEP 5: NORMALIZATION TEST
# ==========================================

original = (
    "Mini Project (Anish) – "
    "*Mini Project Report anish.pdf "
    "— Database: Airtable"
)

normalized = normalize_verification_claim(
    original
)

assert normalized == (
    "Mini Project (Anish) — Database: Airtable"
)

print("\nClaim normalization: PASSED")


# ==========================================
# STEP 6: CONFLICT AGGREGATION TEST
# ==========================================

conflict = aggregate_status([
    {"status": "supported"},
    {"status": "contradicted"}
])

assert conflict == "conflicting_evidence"

print("Conflict aggregation: PASSED")


# ==========================================
# STEP 7: FINAL SUMMARY
# ==========================================

print("\n========== FINAL SUMMARY ==========")

print(f"Passed: {passed}/7")
print(f"Failed: {7 - passed}")

print(
    "Supported:",
    report["supported_claims"]
)

print(
    "Insufficient evidence:",
    report["insufficient_evidence_claims"]
)

print(
    "Contradicted:",
    report["contradicted_claims"]
)

print(
    "Grounding score:",
    report["grounding_score"]
)

print(
    "Citation coverage:",
    report["citation_coverage"]
)

assert passed == 7
assert report["citation_coverage"] == 1.0
assert report["grounding_score"] == 0.5714

print("\nALL INTEGRATION TESTS PASSED")
