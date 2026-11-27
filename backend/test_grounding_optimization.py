
import json

from app.services.vector_store import collection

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
    raise RuntimeError("Evidence chunk not found.")

full_evidence = result["documents"][0]

focused_evidence = (
    "Database Airtable Storing logs, "
    "analytics, and user interactions"
)

if focused_evidence not in " ".join(full_evidence.split()):
    raise RuntimeError("Focused evidence not found in chunk.")

original_claim = (
    "Mini Project (Anish) – "
    "*Mini Project Report anish.pdf "
    "— Database: Airtable "
    "(logs, analytics, user interactions)"
)

cleaned_claim = (
    "Airtable is used to store logs, "
    "analytics and user interactions."
)

experiments = [
    {
        "name": "A - Original claim + Full evidence",
        "claim": original_claim,
        "evidence": full_evidence
    },
    {
        "name": "B - Cleaned claim + Full evidence",
        "claim": cleaned_claim,
        "evidence": full_evidence
    },
    {
        "name": "C - Original claim + Focused evidence",
        "claim": original_claim,
        "evidence": focused_evidence
    },
    {
        "name": "D - Cleaned claim + Focused evidence",
        "claim": cleaned_claim,
        "evidence": focused_evidence
    }
]

results = []

print("\n========== GROUNDING OPTIMIZATION ==========")

for experiment in experiments:

    print("\n" + "=" * 70)

    print(experiment["name"])

    print("\nClaim:")
    print(experiment["claim"])

    print("\nEvidence:")
    print(experiment["evidence"])

    evaluation = evaluate_claim(
        experiment["claim"],
        experiment["evidence"]
    )

    print("\nEvaluation:")

    print(json.dumps(
        evaluation,
        indent=2
    ))

    results.append({
        "experiment": experiment["name"],
        "status": evaluation["status"],
        "relevance": evaluation["relevance_score"],
        "entailment": evaluation["entailment_score"]
    })


print("\n========== EXPERIMENT SUMMARY ==========")

for item in results:

    print(f"\n{item['experiment']}")
    print(f"Status: {item['status']}")
    print(f"Relevance: {item['relevance']}")
    print(f"Entailment: {item['entailment']}")


print("\n========== NEGATIVE CONTROL ==========")

negative_claim = (
    "MongoDB is used to store logs, "
    "analytics and user interactions."
)

negative_result = evaluate_claim(
    negative_claim,
    focused_evidence
)

print(json.dumps(
    negative_result,
    indent=2
))

print("\nGROUNDING OPTIMIZATION TEST COMPLETED")
