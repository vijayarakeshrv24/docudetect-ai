
import json

from app.services.citation_service import (
    validate_citations
)

from app.services.claim_extractor import (
    extract_claims
)


sources = [
    {"source_id": index}
    for index in range(1, 21)
]


# TEST 1: Plural citations

answer = "The project uses React (Sources 1-2)."

normalized, cited = validate_citations(
    answer,
    sources
)

assert "[Source 1]" in normalized
assert "[Source 2]" in normalized
assert len(cited) == 2

print("TEST 1: Plural citations - PASS")


# TEST 2: Reversed citation range

answer = "The project uses MongoDB (Sources 11-10)."

normalized, cited = validate_citations(
    answer,
    sources
)

assert "[Source 10]" in normalized
assert "[Source 11]" in normalized
assert len(cited) == 2

print("TEST 2: Reversed range - PASS")


# TEST 3: Comma-separated citations

answer = "The project uses Docker [Sources 3, 5]."

normalized, cited = validate_citations(
    answer,
    sources
)

assert "[Source 3]" in normalized
assert "[Source 5]" in normalized
assert len(cited) == 2

print("TEST 3: Citation list - PASS")


# TEST 4: Invalid source IDs

answer = "The project uses React [Source 999]."

normalized, cited = validate_citations(
    answer,
    sources
)

assert "[Source 999]" not in normalized
assert len(cited) == 0

print("TEST 4: Invalid citations - PASS")


# TEST 5: Dedicated evidence column

answer = """
| Module | Responsibilities | Evidence |
|---|---|---|
| Code Execution | • Detects runtime.<br>• Executes projects using Docker. | [Source 14] |
"""

normalized, cited = validate_citations(
    answer,
    sources
)

claims = extract_claims(normalized)

assert len(claims) == 2

assert all(
    claim["source_ids"] == [14]
    for claim in claims
)

assert all(
    claim["citation_scope"] == "inherited"
    for claim in claims
)

print("TEST 5: Evidence column - PASS")

print(json.dumps(
    claims,
    indent=2,
    ensure_ascii=False
))


# TEST 6: Project-level citations

answer = """
| Project | Frontend | Database |
|---|---|---|
| Evaluation Hub (Sources 10-11) | React | MongoDB |
"""

normalized, cited = validate_citations(
    answer,
    sources
)

claims = extract_claims(normalized)

assert len(claims) == 2

assert all(
    claim["source_ids"] == [10, 11]
    for claim in claims
)

assert all(
    claim["citation_scope"] == "inherited"
    for claim in claims
)

print("TEST 6: Project-level citations - PASS")

print(json.dumps(
    claims,
    indent=2,
    ensure_ascii=False
))


# TEST 7: Direct citation priority

answer = """
| Project | Frontend | Database |
|---|---|---|
| Evaluation Hub [Source 1] | React [Source 2] | MongoDB |
"""

claims = extract_claims(answer)

assert len(claims) == 2

assert claims[0]["source_ids"] == [2]
assert claims[0]["citation_scope"] == "direct"

assert claims[1]["source_ids"] == [1]
assert claims[1]["citation_scope"] == "inherited"

print("TEST 7: Direct citation priority - PASS")


# TEST 8: Missing-information blockquote

answer = """
> **Not specified in the retrieved documentation.**
"""

claims = extract_claims(answer)

assert len(claims) == 0

print("TEST 8: Missing information - PASS")


# TEST 9: Unsupported evidence marker

answer = (
    "Not specified in the retrieved "
    "documentation. [No evidence found]"
)

normalized, cited = validate_citations(
    answer,
    sources
)

claims = extract_claims(normalized)

assert "[No evidence found]" not in normalized
assert len(claims) == 0

print("TEST 9: Unsupported marker - PASS")


# TEST 10: Empty table placeholders

answer = """
| Project | Database | Encryption | Hosting |
|---|---|---|---|
| Customer Care | Airtable [Source 1] | Not specified | — |
"""

claims = extract_claims(answer)

assert len(claims) == 1

assert claims[0]["source_ids"] == [1]

print("TEST 10: Empty table placeholders - PASS")


# TEST 11: Preserve uncited factual claims

answer = "The project uses MongoDB."

claims = extract_claims(answer)

assert len(claims) == 1

assert claims[0]["source_ids"] == []

assert claims[0]["citation_scope"] == "none"

print("TEST 11: Uncited claim detection - PASS")


# TEST 12: Ordinary Markdown brackets

answer = "Refer to [Documentation](https://example.com)."

normalized, cited = validate_citations(
    answer,
    sources
)

assert normalized == answer

assert len(cited) == 0

print("TEST 12: Markdown preservation - PASS")


print("\n======================================")
print("ALL 12 ROBUSTNESS TESTS PASSED")
print("======================================")
