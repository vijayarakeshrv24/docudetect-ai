
import json

from app.services.grounding_service import (
    validate_grounding,
    evaluate_combined_evidence
)


source_evidence = {
    1: (
        "The application uses MongoDB "
        "as its database."
    ),
    2: (
        "Student assessment results are stored "
        "in the application's database."
    )
}


claim = (
    "The application uses MongoDB "
    "to store student assessment results."
)


print("\n========== COMBINED EVIDENCE TEST ==========\n")


combined_result = evaluate_combined_evidence(
    claim,
    [1, 2],
    source_evidence
)

print(json.dumps(
    combined_result,
    indent=2
))


print("\n========== COMPLETE GROUNDING TEST ==========\n")


answer = (
    claim + " [Source 1][Source 2]"
)


report = validate_grounding(
    answer,
    source_evidence
)


print(json.dumps(
    report,
    indent=2
))


assert report["total_claims"] == 1

assert report["uncited_claims"] == 0

assert report["citation_coverage"] == 1.0

assert combined_result["source_ids"] == [1, 2]


print("\nCombined evidence structure test passed.")
