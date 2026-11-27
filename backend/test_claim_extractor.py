
import json

from app.services.claim_extractor import extract_claims


# TEST 1: Simple factual claim

answer = """
The project uses MongoDB. [Source 1]
"""

claims = extract_claims(answer)

assert len(claims) == 1
assert claims[0]["source_ids"] == [1]

print("TEST 1: Simple claim - PASS")


# TEST 2: Multiple cited statements

answer = """
Voice conversations are stored in Airtable [Source 6]; backend services handle data transfer [Source 13].
"""

claims = extract_claims(answer)

assert len(claims) == 2
assert claims[0]["source_ids"] == [6]
assert claims[1]["source_ids"] == [13]

print("TEST 2: Citation boundaries - PASS")


# TEST 3: Technology comparison table

answer = """
| Project | Frontend | Backend | Database |
|---|---|---|---|
| Evaluation Hub | React [Source 1] | Node.js [Source 2] | MongoDB [Source 3] |
| Customer Care | Next.js [Source 4] | Node.js [Source 5] | Airtable [Source 6] |
"""

claims = extract_claims(answer)

assert len(claims) == 6

assert claims[0]["source_ids"] == [1]
assert claims[1]["source_ids"] == [2]
assert claims[2]["source_ids"] == [3]

assert "Evaluation Hub" in claims[0]["claim"]

print("TEST 3: Table extraction - PASS")

print(json.dumps(claims, indent=2))


# TEST 4: Module descriptions

answer = """
| # | Module | Responsibilities |
|---|---|---|
| 1 | Automated Code Execution Module | • Detects project runtime.<br>• Executes projects using Docker.<br>• Captures execution output. [Source 14] |
"""

claims = extract_claims(answer)

assert len(claims) == 3

assert all(
    item["source_ids"] == [14]
    for item in claims
)

assert all(
    "Automated Code Execution Module"
    in item["claim"]
    for item in claims
)

print("TEST 4: Module bullet extraction - PASS")

print(json.dumps(claims, indent=2))


# TEST 5: Missing information

answer = """
| Project | Database | Encryption |
|---|---|---|
| Customer Care | Airtable [Source 1] | Not specified |
"""

claims = extract_claims(answer)

assert len(claims) == 1

print("TEST 5: Missing information - PASS")


# TEST 6: Unrelated question response

answer = (
    "The requested information was not found "
    "in the uploaded documents."
)

claims = extract_claims(answer)

assert len(claims) == 0

print("TEST 6: Refusal response - PASS")


# TEST 7: Uncited factual claim

answer = """
The application uses MongoDB.
"""

claims = extract_claims(answer)

assert len(claims) == 1
assert claims[0]["source_ids"] == []

print("TEST 7: Uncited claim - PASS")


# TEST 8: Multiple citations for one claim

answer = """
The project uses Docker. [Source 1][Source 2]
"""

claims = extract_claims(answer)

assert len(claims) == 1
assert claims[0]["source_ids"] == [1, 2]

print("TEST 8: Multiple citations - PASS")


# TEST 9: Preserve technical identifiers

answer = """
The file is vector_store.py. [Source 1]
"""

claims = extract_claims(answer)

assert "vector_store.py" in claims[0]["claim"]

print("TEST 9: Technical identifiers - PASS")


print("\n======================================")
print("ALL 9 CLAIM EXTRACTION TESTS PASSED")
print("======================================")
