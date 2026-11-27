
import re
from functools import lru_cache

import numpy as np
import torch

from sentence_transformers import CrossEncoder

from app.services.embedding_service import (
    generate_embeddings
)
from app.services.claim_extractor import extract_claims
from app.services.evidence_selector import select_evidence

# ==========================================
# CONFIGURATION
# ==========================================

MODEL_NAME = "cross-encoder/nli-deberta-v3-small"

SUPPORT_THRESHOLD = 0.70
CONTRADICTION_THRESHOLD = 0.70
RELEVANCE_THRESHOLD = 0.50

CITATION_PATTERN = re.compile(
    r"\[Source\s+(\d+)\]",
    re.IGNORECASE
)


# ==========================================
# STEP 1: LOAD NLI MODEL
# ==========================================

@lru_cache(maxsize=1)
def get_nli_model():

    print("Loading grounding validation model...")

    model = CrossEncoder(
        MODEL_NAME,
        max_length=512
    )

    print("Grounding validation model loaded.")

    return model


# ==========================================
# STEP 2: CALCULATE EVIDENCE RELEVANCE
# ==========================================

def calculate_relevance(claim, evidence):

    embeddings = generate_embeddings([
        claim,
        evidence
    ])

    claim_vector = np.asarray(embeddings[0])

    evidence_vector = np.asarray(embeddings[1])

    denominator = (
        np.linalg.norm(claim_vector)
        * np.linalg.norm(evidence_vector)
    )

    if denominator == 0:
        return 0.0

    similarity = (
        np.dot(claim_vector, evidence_vector)
        / denominator
    )

    return float(similarity)


# ==========================================
# STEP 3: EVALUATE CLAIM AGAINST EVIDENCE
# ==========================================

def evaluate_claim(claim, evidence):

    # Check semantic relevance

    relevance_score = calculate_relevance(
        claim,
        evidence
    )

    # Filter irrelevant evidence before NLI

    if relevance_score < RELEVANCE_THRESHOLD:

        return {
            "status": "insufficient_evidence",
            "relevance_score": round(
                relevance_score, 4
            ),
            "entailment_score": None,
            "neutral_score": None,
            "contradiction_score": None,
            "nli_executed": False,
            "reason": "Low evidence relevance"
        }

    # Load NLI model

    model = get_nli_model()

    encoded = model.tokenizer(evidence, claim, truncation=False, verbose=False)
    if len(encoded["input_ids"]) > 512:
        return {
            "status": "insufficient_evidence",
            "relevance_score": round(relevance_score, 4),
            "entailment_score": None,
            "neutral_score": None,
            "contradiction_score": None,
            "nli_executed": False,
            "reason": "Evidence exceeds NLI token limit"
        }

    # Perform natural language inference

    scores = model.predict(
        [(evidence, claim)],
        activation_fn=torch.nn.Identity(),
        apply_softmax=True
    )[0]

    # Read model label configuration

    label_mapping = model.model.config.id2label

    probabilities = {
        str(label_mapping[index]).lower(): float(score)
        for index, score in enumerate(scores)
    }

    required_labels = {
        "entailment",
        "neutral",
        "contradiction"
    }

    if not required_labels.issubset(probabilities):

        raise RuntimeError(
            f"Unexpected NLI labels: {label_mapping}"
        )

    entailment = probabilities["entailment"]

    neutral = probabilities["neutral"]

    contradiction = probabilities["contradiction"]

    # Classify claim

    if contradiction >= CONTRADICTION_THRESHOLD:

        status = "contradicted"

        reason = (
            "Possible contradiction detected by NLI"
        )

    elif entailment >= SUPPORT_THRESHOLD:

        status = "supported"

        reason = (
            "Evidence supports the claim according to NLI"
        )

    else:

        status = "insufficient_evidence"

        reason = (
            "NLI could not establish sufficient support"
        )

    # Return evaluation results

    return {
        "status": status,
        "relevance_score": round(
            relevance_score, 4
        ),
        "entailment_score": round(
            entailment, 4
        ),
        "neutral_score": round(
            neutral, 4
        ),
        "contradiction_score": round(
            contradiction, 4
        ),
        "nli_executed": True,
        "reason": reason
    }


# ==========================================
# STEP 4: EXTRACT CLAIMS AND CITATIONS
# ==========================================


def evaluate_combined_evidence(
    claim,
    source_ids,
    source_evidence
):

    if len(source_ids) < 2:
        return None

    combined_evidence = "\n\n".join(
        source_evidence[source_id]
        for source_id in source_ids
    )

    # Avoid silently truncating combined evidence

    model = get_nli_model()

    encoded = model.tokenizer(
        combined_evidence,
        claim,
        truncation=False,
        verbose=False
    )

    if len(encoded["input_ids"]) > 512:

        return {
            "source_ids": source_ids,
            "status": "insufficient_evidence",
            "nli_executed": False,
            "reason": (
                "Combined evidence exceeds "
                "the NLI token limit"
            )
        }

    result = evaluate_claim(
        claim,
        combined_evidence
    )

    return {
        "source_ids": source_ids,
        **result
    }

# ==========================================
# STEP 5: VALIDATE ALL EXTRACTED CLAIMS
# ==========================================


def normalize_verification_claim(claim):
    # Remove only explicit PDF filename suffixes in table subjects.
    # Preserve project names, technical identifiers and negation.
    if " — " in claim:
        subject, body = claim.split(" — ", 1)
        subject = re.sub(r"\s+[–—-]\s+\*?[^\n]*?\.pdf\*?$", "", subject, flags=re.I)
        return f"{subject} — {body}"
    return claim


def aggregate_status(evaluations):
    statuses = {item["status"] for item in evaluations}
    if "conflicting_evidence" in statuses or {"supported", "contradicted"} <= statuses:
        return "conflicting_evidence"
    if "contradicted" in statuses:
        return "contradicted"
    if "supported" in statuses:
        return "supported"
    return "insufficient_evidence"


def evaluate_source(claim, evidence):
    verification_claim = normalize_verification_claim(claim)
    baseline = evaluate_claim(verification_claim, evidence)
    focused = []
    seen = {" ".join(evidence.split())}
    for passage in select_evidence(verification_claim, evidence, top_k=3):
        text = passage["evidence"]
        key = " ".join(text.split())
        if key in seen:
            continue
        seen.add(key)
        if key not in " ".join(evidence.split()):
            raise ValueError("Selected evidence is not in cited chunk")
        result = evaluate_claim(verification_claim, text)
        focused.append({"evidence": text, **result})
    status = aggregate_status([baseline, *focused])
    # Scores describe a representative evaluation, not a combined probability.
    matching = [x for x in [baseline, *focused] if x["status"] == status]
    representative = max(matching, key=lambda x: x["relevance_score"]) if matching else baseline
    return {
        **representative,
        "status": status,
        "reason": "Conflicting full or focused evidence" if status == "conflicting_evidence" else representative["reason"],
        "verification_claim": verification_claim,
        "full_evaluation": baseline,
        "focused_evaluations": focused,
    }


def validate_grounding(answer, source_evidence):

    claims = extract_claims(answer)

    claim_details = []

    combined_checks = 0

    combined_supported = 0

    for item in claims:

        claim = item["claim"]

        source_ids = item["source_ids"]

        citation_scope = item.get(
            "citation_scope",
            "none"
        )

        valid_ids = [
            source_id
            for source_id in source_ids
            if source_id in source_evidence
        ]

        # Handle uncited claims

        if not valid_ids:

            claim_details.append({
                "claim": claim,
                "source_ids": source_ids,
                "citation_scope": citation_scope,
                "status": "uncited"
            })

            continue

        evaluations = []

        # STEP 1: Evaluate individual sources

        for source_id in valid_ids:

            evidence = source_evidence[source_id]

            result = evaluate_source(
                claim,
                evidence
            )

            evaluations.append({
                "source_id": source_id,
                **result
            })

        # STEP 2: Check individual evidence results

        has_support = any(
            evaluation["status"] == "supported"
            for evaluation in evaluations
        )

        has_contradiction = any(
            evaluation["status"] == "contradicted"
            for evaluation in evaluations
        )

        combined_evaluation = None

        verification_method = "individual"

        # STEP 3: Determine initial claim status

        if any(e["status"] == "conflicting_evidence" for e in evaluations) or (has_support and has_contradiction):

            status = "conflicting_evidence"

        elif has_contradiction:

            status = "contradicted"

        elif has_support:

            status = "supported"

        else:

            status = "insufficient_evidence"

        # STEP 4: Try combined evidence
        # when individual sources are insufficient

        if (
            status == "insufficient_evidence"
            and len(valid_ids) > 1
        ):

            combined_checks += 1

            combined_evaluation = (
                evaluate_combined_evidence(
                    claim,
                    valid_ids,
                    source_evidence
                )
            )

            if combined_evaluation:

                if (
                    combined_evaluation["status"]
                    == "supported"
                ):

                    status = "supported"

                    verification_method = "combined"

                    combined_supported += 1

                elif (
                    combined_evaluation["status"]
                    == "contradicted"
                ):

                    status = "contradicted"

                    verification_method = "combined"

        # STEP 5: Build claim result

        claim_result = {
            "claim": claim,
            "source_ids": valid_ids,
            "citation_scope": citation_scope,
            "status": status,
            "verification_method": (
                verification_method
            ),
            "source_evaluations": evaluations
        }

        if combined_evaluation is not None:

            claim_result[
                "combined_evaluation"
            ] = combined_evaluation

        claim_details.append(claim_result)

    # STEP 6: Calculate grounding metrics

    total_claims = len(claim_details)

    counts = {
        "supported": 0,
        "insufficient_evidence": 0,
        "contradicted": 0,
        "conflicting_evidence": 0,
        "uncited": 0
    }

    for item in claim_details:

        counts[item["status"]] += 1

    grounding_score = (
        round(
            counts["supported"] / total_claims,
            4
        )
        if total_claims
        else None
    )

    # Calculate direct citation coverage

    direct_citations = sum(
        1
        for item in claim_details
        if (
            item["citation_scope"] == "direct"
            and item["status"] != "uncited"
        )
    )

    citation_coverage = (
        round(
            direct_citations / total_claims,
            4
        )
        if total_claims
        else None
    )

    # STEP 7: Determine overall grounding status

    if total_claims == 0:

        status = "not_applicable"

    elif counts["supported"] == total_claims:

        status = "grounded"

    elif counts["supported"] > 0:

        status = "partially_grounded"

    else:

        status = "not_verified"

    # STEP 8: Return grounding report

    return {
        "status": status,
        "total_claims": total_claims,
        "supported_claims": counts["supported"],
        "insufficient_evidence_claims": (
            counts["insufficient_evidence"]
        ),
        "contradicted_claims": (
            counts["contradicted"]
        ),
        "conflicting_claims": (
            counts["conflicting_evidence"]
        ),
        "uncited_claims": counts["uncited"],
        "grounding_score": grounding_score,
        "citation_coverage": citation_coverage,
        "combined_evidence_checks": combined_checks,
        "combined_supported_claims": combined_supported,
        "claim_details": claim_details
    }

