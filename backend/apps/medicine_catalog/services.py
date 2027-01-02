from decimal import Decimal

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.manufacturers.models import Manufacturer

from .matching import find_duplicate_candidates
from .models import (
    CatalogueReview,
    CatalogueSubmission,
    Medicine,
    MedicineCategory,
    MedicineRevision,
    MedicineVariant,
)
from .normalization import normalize_submission_payload, normalize_text
from .scoring import compute_confidence_score


def create_medicine_revision(*, medicine: Medicine, changed_by=None, change_reason: str = "") -> MedicineRevision:
    """Creates an immutable revision snapshot of the current Medicine state."""
    last_version = medicine.revisions.aggregate(max_v=Max("version"))["max_v"] or 0
    return MedicineRevision.objects.create(
        medicine=medicine,
        version=last_version + 1,
        data_snapshot={
            "brand_name": medicine.brand_name,
            "generic_name": medicine.generic_name,
            "dosage_form": medicine.dosage_form,
            "manufacturer_id": str(medicine.manufacturer_id) if medicine.manufacturer_id else None,
            "category_id": str(medicine.category_id),
            "composition": medicine.composition,
            "prescription_classification": medicine.prescription_classification,
            "catalogue_status": medicine.catalogue_status,
        },
        changed_by=changed_by,
        change_reason=change_reason,
    )


@transaction.atomic
def process_submission(submission_id) -> CatalogueSubmission:
    """Runs normalization, duplicate detection, and confidence scoring idempotently."""
    submission = CatalogueSubmission.objects.select_for_update().get(id=submission_id)

    # Idempotency guard: do not re-process already finalized submissions
    if submission.status in (CatalogueSubmission.Status.APPROVED, CatalogueSubmission.Status.REJECTED):
        return submission

    submission.status = CatalogueSubmission.Status.PROCESSING
    submission.save(update_fields=["status", "updated_at"])

    normalized = normalize_submission_payload(submission.raw_data or {})
    submission.normalized_data = normalized
    submission.status = CatalogueSubmission.Status.DUPLICATE_CHECK
    submission.save(update_fields=["normalized_data", "status", "updated_at"])

    duplicates = find_duplicate_candidates(normalized)
    score, _routing = compute_confidence_score(normalized, duplicates)

    submission.possible_duplicates = duplicates
    submission.confidence_score = score
    # Always route to pending_review if ambiguous/new so human reviewers confirm clinical/regulatory metadata
    submission.status = CatalogueSubmission.Status.PENDING_REVIEW
    submission.processed_at = timezone.now()
    submission.save(
        update_fields=[
            "possible_duplicates",
            "confidence_score",
            "status",
            "processed_at",
            "updated_at",
        ]
    )
    return submission


@transaction.atomic
def approve_submission(
    *,
    submission: CatalogueSubmission,
    reviewer,
    notes: str = "",
    link_medicine_id=None,
    request=None,
) -> tuple[CatalogueSubmission, Medicine]:
    """Approves a submission by linking an existing medicine or creating a new verified master record."""
    if link_medicine_id:
        medicine = Medicine.objects.get(id=link_medicine_id)
        decision = CatalogueReview.Decision.MERGED
    else:
        norm = submission.normalized_data or normalize_submission_payload(submission.raw_data or {})
        mfr = None
        if norm.get("manufacturer"):
            mfr, _ = Manufacturer.objects.get_or_create(
                normalized_name=norm["normalized_manufacturer"] or normalize_text(norm["manufacturer"]),
                defaults={"name": norm["manufacturer"], "country": "India"},
            )
        category = MedicineCategory.objects.filter(is_active=True).first()
        if category is None:
            category = MedicineCategory.objects.create(
                name="General",
                slug="general",
                is_active=True,
            )
        medicine = Medicine.objects.create(
            brand_name=norm.get("brand_name", ""),
            generic_name=norm.get("generic_name") or norm.get("brand_name") or "Unknown",
            normalized_brand_name=norm.get("normalized_brand_name", ""),
            normalized_generic_name=norm.get("normalized_generic_name", ""),
            manufacturer=mfr,
            dosage_form=norm.get("dosage_form") or "Tablet",
            category=category,
            catalogue_status=Medicine.CatalogueStatus.VERIFIED,
            is_active=True,
        )
        strength_str = norm.get("strength") or ""
        pack_size = Decimal(str(norm["pack_size"])) if norm.get("pack_size") else None
        MedicineVariant.objects.create(
            medicine=medicine,
            variant_name=f"{medicine.brand_name or medicine.generic_name} {strength_str} {medicine.dosage_form}".strip(),
            strength=strength_str or "Standard",
            dosage_form=medicine.dosage_form,
            pack_size=pack_size,
            pack_unit=norm.get("pack_unit", ""),
            barcode=norm.get("barcode", ""),
        )
        create_medicine_revision(
            medicine=medicine,
            changed_by=reviewer,
            change_reason=f"Approved from submission {submission.id}",
        )
        decision = CatalogueReview.Decision.APPROVED

    submission.medicine = medicine
    submission.status = CatalogueSubmission.Status.APPROVED
    submission.save(update_fields=["medicine", "status", "updated_at"])

    CatalogueReview.objects.create(
        submission=submission,
        reviewer=reviewer,
        decision=decision,
        linked_medicine=medicine,
        notes=notes,
    )
    log_audit_event(
        action="catalogue_submission_approved",
        entity_type="CatalogueSubmission",
        entity_id=submission.id,
        actor=reviewer,
        pharmacy=submission.pharmacy,
        new_state={"decision": decision, "medicine_id": str(medicine.id)},
        request=request,
    )
    return submission, medicine


@transaction.atomic
def reject_submission(
    *,
    submission: CatalogueSubmission,
    reviewer,
    notes: str = "",
    request=None,
) -> CatalogueSubmission:
    submission.status = CatalogueSubmission.Status.REJECTED
    submission.save(update_fields=["status", "updated_at"])

    CatalogueReview.objects.create(
        submission=submission,
        reviewer=reviewer,
        decision=CatalogueReview.Decision.REJECTED,
        notes=notes,
    )
    log_audit_event(
        action="catalogue_submission_rejected",
        entity_type="CatalogueSubmission",
        entity_id=submission.id,
        actor=reviewer,
        pharmacy=submission.pharmacy,
        new_state={"status": "rejected", "notes": notes},
        request=request,
    )
    return submission
