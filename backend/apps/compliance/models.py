from django.conf import settings
from django.db import models

from common.models import SoftDeleteModel, TimestampedModel, UUIDModel
from common.validators import validate_state_code


class DocumentType(models.TextChoices):
    RETAIL_DRUG_LICENSE = "retail_drug_license", "Retail Drug Licence"
    WHOLESALE_DRUG_LICENSE = "wholesale_drug_license", "Wholesale Drug Licence"
    GST_CERTIFICATE = "gst_certificate", "GST Certificate"
    PAN = "pan", "PAN"
    PHARMACIST_REGISTRATION = "pharmacist_registration", "Pharmacist Registration"
    SHOP_ESTABLISHMENT = "shop_establishment", "Shop Establishment"
    IDENTITY_PROOF = "identity_proof", "Identity Proof"
    OTHER = "other", "Other"


class PharmacyDocument(UUIDModel, TimestampedModel, SoftDeleteModel):
    """Stores legal/licensing documents in private object storage (never public URLs)."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        UNDER_REVIEW = "under_review", "Under Review"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"
        EXPIRED = "expired", "Expired"

    pharmacy = models.ForeignKey(
        "pharmacies.Pharmacy",
        on_delete=models.PROTECT,
        related_name="documents",
    )
    document_type = models.CharField(max_length=50, choices=DocumentType.choices)
    document_number = models.CharField(max_length=100, blank=True)
    issuing_authority = models.CharField(max_length=255, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    file_key = models.CharField(max_length=500)
    verification_status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    rejection_reason = models.TextField(blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="verified_documents",
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["pharmacy", "document_type"]),
            models.Index(fields=["verification_status", "expiry_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.pharmacy.pharmacy_name} - {self.document_type} ({self.verification_status})"


class PharmacyDocumentVersion(UUIDModel, models.Model):
    """Retains historical uploaded versions whenever a compliance document is replaced."""

    document = models.ForeignKey(
        PharmacyDocument,
        on_delete=models.PROTECT,
        related_name="versions",
    )
    version_number = models.PositiveIntegerField()
    file_key = models.CharField(max_length=500)
    document_number = models.CharField(max_length=100, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "version_number"],
                name="unique_document_version_number",
            ),
        ]


class RegisteredPharmacist(UUIDModel, TimestampedModel):
    pharmacy = models.ForeignKey(
        "pharmacies.Pharmacy",
        on_delete=models.PROTECT,
        related_name="pharmacists",
    )
    full_name = models.CharField(max_length=255)
    registration_number = models.CharField(max_length=100)
    registration_state = models.CharField(max_length=2, validators=[validate_state_code])
    qualification = models.CharField(max_length=150)
    registration_valid_until = models.DateField(null=True, blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=PharmacyDocument.Status.choices,
        default=PharmacyDocument.Status.PENDING,
    )
    certificate_document = models.ForeignKey(
        PharmacyDocument,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["registration_state", "registration_number"],
                name="unique_state_pharmacist_registration",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.registration_state}-{self.registration_number})"


class ComplianceRequirement(UUIDModel, TimestampedModel):
    """Data-driven central, state-specific, and licence-category compliance rules."""

    class JurisdictionLevel(models.TextChoices):
        CENTRAL = "central", "Central"
        STATE = "state", "State"
        LICENCE_CATEGORY = "licence_category", "Licence Category"

    jurisdiction_level = models.CharField(
        max_length=30,
        choices=JurisdictionLevel.choices,
        default=JurisdictionLevel.CENTRAL,
    )
    state_code = models.CharField(max_length=2, blank=True)
    business_type = models.CharField(max_length=40, blank=True)
    document_type = models.CharField(max_length=50, choices=DocumentType.choices)
    is_mandatory = models.BooleanField(default=True)
    requires_expiry = models.BooleanField(default=False)
    public_visibility = models.BooleanField(default=False)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)
    rule_reference = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["jurisdiction_level", "state_code", "is_active"]),
            models.Index(fields=["document_type", "effective_from"]),
        ]

    def __str__(self) -> str:
        scope = self.state_code or self.jurisdiction_level
        return f"{self.document_type} ({scope})"
