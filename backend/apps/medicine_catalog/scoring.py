from decimal import Decimal

AUTO_APPROVE_THRESHOLD = Decimal("0.9800")
HUMAN_REVIEW_THRESHOLD = Decimal("0.8500")


def compute_confidence_score(normalized: dict, duplicates: list[dict]) -> tuple[Decimal, str]:
    """Calculates a deterministic engineering confidence score (0.0000 - 1.0000).

    Note: A high score reflects metadata completeness and normalization certainty only;
    it never establishes clinical safety, authenticity, or legal classification.
    """
    score = Decimal("0.0000")

    if normalized.get("normalized_generic_name"):
        score += Decimal("0.3000")
    if normalized.get("dosage_form"):
        score += Decimal("0.2000")
    if normalized.get("strength_parsed"):
        score += Decimal("0.2000")
    if normalized.get("normalized_manufacturer"):
        score += Decimal("0.1500")
    if normalized.get("brand_name"):
        score += Decimal("0.1000")
    if normalized.get("barcode") or normalized.get("pack_size"):
        score += Decimal("0.0500")

    # Penalize ambiguity if close fuzzy/duplicate matches exist so humans review carefully
    if duplicates:
        top = duplicates[0]
        if top["match_type"] in ("exact_barcode", "exact_structured"):
            return Decimal("0.9900"), "link_existing_or_review"
        score = max(Decimal("0.0000"), score - Decimal("0.1000"))

    score = min(Decimal("1.0000"), score.quantize(Decimal("0.0001")))

    if score >= AUTO_APPROVE_THRESHOLD:
        return score, "auto_approve_eligible"
    if score >= HUMAN_REVIEW_THRESHOLD:
        return score, "human_review"
    return score, "manual_correction"
