from difflib import SequenceMatcher

from django.db.models import Q

from .models import Medicine, MedicineVariant
from .normalization import normalize_manufacturer_name, parse_strength


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def find_duplicate_candidates(normalized: dict, *, limit: int = 10) -> list[dict]:
    """Finds potential duplicate medicines/variants while respecting the branded-product guard.

    Rule: Two medicines with different brand names sharing the same active ingredient
    must NOT be treated as exact duplicates solely because ingredients match.
    """
    candidates: list[dict] = []
    seen_variant_ids: set[str] = set()

    barcode = normalized.get("barcode") or ""
    norm_brand = normalized.get("normalized_brand_name") or ""
    norm_generic = normalized.get("normalized_generic_name") or ""
    dosage_form = normalized.get("dosage_form") or ""
    norm_mfr = normalized.get("normalized_manufacturer") or ""
    target_strength = (normalized.get("strength_parsed") or {}).get("canonical") or ""

    # 1. Exact barcode match (highest priority)
    if barcode:
        barcode_variants = (
            MedicineVariant.objects.filter(Q(barcode=barcode) | Q(barcodes__code=barcode), is_active=True)
            .select_related("medicine", "medicine__manufacturer")
        )
        for v in barcode_variants:
            vid = str(v.id)
            if vid in seen_variant_ids:
                continue
            seen_variant_ids.add(vid)
            candidates.append(
                {
                    "medicine_id": str(v.medicine_id),
                    "variant_id": vid,
                    "brand_name": v.medicine.brand_name,
                    "generic_name": v.medicine.generic_name,
                    "strength": v.strength,
                    "dosage_form": v.dosage_form,
                    "match_type": "exact_barcode",
                    "score": 1.0,
                }
            )

    # 2. Structured / fuzzy scan across active master medicines
    medicines = (
        Medicine.objects.filter(is_active=True)
        .select_related("manufacturer")
        .prefetch_related("variants")
    )

    for med in medicines:
        med_brand = med.normalized_brand_name or ""
        med_generic = med.normalized_generic_name or ""
        med_mfr = normalize_manufacturer_name(med.manufacturer.name) if med.manufacturer else ""

        brand_sim = _similarity(norm_brand, med_brand) if (norm_brand and med_brand) else 0.0
        generic_sim = _similarity(norm_generic, med_generic) if (norm_generic and med_generic) else 0.0
        form_match = bool(dosage_form and med.dosage_form.lower() == dosage_form.lower())
        mfr_match = bool(norm_mfr and med_mfr and _similarity(norm_mfr, med_mfr) >= 0.85)

        # Branded-product non-merge guard:
        # If both submission and existing medicine specify distinct brand names, never flag as exact duplicate.
        distinct_brands = bool(norm_brand and med_brand and brand_sim < 0.85)

        for variant in med.variants.all():
            vid = str(variant.id)
            if vid in seen_variant_ids:
                continue
            v_strength = (parse_strength(variant.strength) or {}).get("canonical") or ""
            strength_match = bool(target_strength and v_strength and target_strength == v_strength)

            if not distinct_brands:
                # Exact structured match (same brand or generic-only submission + form + strength)
                if ((norm_brand and brand_sim >= 0.95) or (not norm_brand and generic_sim >= 0.95)) and form_match and strength_match:
                    seen_variant_ids.add(vid)
                    candidates.append(
                        {
                            "medicine_id": str(med.id),
                            "variant_id": vid,
                            "brand_name": med.brand_name,
                            "generic_name": med.generic_name,
                            "strength": variant.strength,
                            "dosage_form": variant.dosage_form,
                            "match_type": "exact_structured" if (mfr_match or not norm_mfr) else "high_similarity",
                            "score": 0.99 if (mfr_match or not norm_mfr) else 0.92,
                        }
                    )
                    continue

            # Fuzzy candidate (generic + form + strength, only when not suppressed as distinct brand)
            if not distinct_brands and generic_sim >= 0.80 and form_match:
                score = round((generic_sim * 0.6) + (0.25 if strength_match else 0.0) + (0.15 if mfr_match else 0.0), 4)
                if score >= 0.70:
                    seen_variant_ids.add(vid)
                    candidates.append(
                        {
                            "medicine_id": str(med.id),
                            "variant_id": vid,
                            "brand_name": med.brand_name,
                            "generic_name": med.generic_name,
                            "strength": variant.strength,
                            "dosage_form": variant.dosage_form,
                            "match_type": "fuzzy",
                            "score": score,
                        }
                    )

    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates[:limit]
