from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import SoftDeleteModel, TimestampedModel, UUIDModel


class MedicineCategory(UUIDModel, TimestampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, max_length=160)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Medicine categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ActiveIngredient(UUIDModel, TimestampedModel):
    name = models.CharField(max_length=255, unique=True)
    normalized_name = models.CharField(max_length=255, db_index=True, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class CatalogueSource(UUIDModel, TimestampedModel):
    """Provenance and licensing metadata for external or submitted catalogue sources."""

    class SourceType(models.TextChoices):
        MANUFACTURER = "manufacturer", "Manufacturer Catalogue"
        DISTRIBUTOR = "distributor", "Authorized Distributor"
        PHARMACY_SUBMISSION = "pharmacy_submission", "Pharmacy Submission"
        GOVERNMENT = "government", "Government Database"
        LICENSED_PROVIDER = "licensed_provider", "Licensed Data Provider"
        MANUAL_SEED = "manual_seed", "Manual / Seed"

    name = models.CharField(max_length=255)
    source_type = models.CharField(max_length=40, choices=SourceType.choices)
    license_reference = models.TextField(blank=True)
    redistribution_permitted = models.BooleanField(default=False)
    website = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.name} ({self.source_type})"


class Medicine(UUIDModel, TimestampedModel, SoftDeleteModel):
    """Layer 1: Shared master medicine entity (commercial/pricing data never lives here)."""

    class CatalogueStatus(models.TextChoices):
        PROCESSING = "processing", "Processing"
        PENDING_REVIEW = "pending_review", "Pending Review"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"
        ARCHIVED = "archived", "Archived"

    brand_name = models.CharField(max_length=255, blank=True, db_index=True)
    generic_name = models.CharField(max_length=255, db_index=True)
    normalized_brand_name = models.CharField(max_length=255, blank=True, db_index=True)
    normalized_generic_name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True)
    manufacturer = models.ForeignKey(
        "manufacturers.Manufacturer",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="medicines",
    )
    dosage_form = models.CharField(max_length=100)
    composition = models.JSONField(default=list, blank=True)
    category = models.ForeignKey(
        MedicineCategory,
        on_delete=models.PROTECT,
        related_name="medicines",
    )
    primary_image = models.URLField(blank=True)
    prescription_classification = models.CharField(max_length=30, blank=True)
    catalogue_status = models.CharField(
        max_length=30,
        choices=CatalogueStatus.choices,
        default=CatalogueStatus.PROCESSING,
    )
    source = models.ForeignKey(
        CatalogueSource,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="medicines",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["catalogue_status", "is_active"]),
            models.Index(fields=["normalized_brand_name", "dosage_form"]),
            models.Index(fields=["normalized_generic_name", "dosage_form"]),
        ]

    def __str__(self) -> str:
        label = self.brand_name or self.generic_name
        return f"{label} ({self.dosage_form})"


class MedicineIngredient(UUIDModel, models.Model):
    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.CASCADE,
        related_name="ingredients",
    )
    ingredient = models.ForeignKey(
        ActiveIngredient,
        on_delete=models.PROTECT,
        related_name="medicine_links",
    )
    strength_value = models.DecimalField(max_digits=12, decimal_places=4)
    strength_unit = models.CharField(max_length=30)
    basis = models.CharField(max_length=100, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["medicine", "ingredient", "strength_value", "strength_unit", "basis"],
                name="unique_medicine_ingredient_strength",
            ),
            models.CheckConstraint(
                condition=Q(strength_value__gt=0),
                name="ingredient_strength_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.ingredient.name} {self.strength_value} {self.strength_unit}"


class MedicineVariant(UUIDModel, TimestampedModel, SoftDeleteModel):
    """Specific strength, formulation, route, and pack size referenced by pharmacy listings."""

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name="variants",
    )
    variant_name = models.CharField(max_length=255)
    strength = models.CharField(max_length=100)
    dosage_form = models.CharField(max_length=100)
    route = models.CharField(max_length=50, blank=True, default="Oral")
    pack_size = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    pack_unit = models.CharField(max_length=30, blank=True)
    barcode = models.CharField(max_length=100, blank=True)
    hsn_code = models.CharField(max_length=10, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["strength", "dosage_form"]),
            models.Index(fields=["barcode"]),
            models.Index(fields=["hsn_code"]),
        ]

    def __str__(self) -> str:
        return f"{self.variant_name} ({self.strength} {self.dosage_form})"


class MedicineBarcode(UUIDModel, TimestampedModel):
    """Supports multiple manufacturer or packaging barcodes per variant."""

    variant = models.ForeignKey(
        MedicineVariant,
        on_delete=models.CASCADE,
        related_name="barcodes",
    )
    code = models.CharField(max_length=100, unique=True)
    barcode_type = models.CharField(max_length=30, default="EAN-13")
    is_primary = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.code} ({self.barcode_type})"


class MedicineImage(UUIDModel, TimestampedModel):
    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image_key = models.CharField(max_length=500)
    image_url = models.URLField(blank=True)
    alt_text = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    source_attribution = models.CharField(max_length=255, blank=True)
    rights_verified = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"Image for {self.medicine_id}"


class MedicineRevision(UUIDModel, models.Model):
    """Immutable snapshot of a master medicine record for audit and history."""

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name="revisions",
    )
    version = models.PositiveIntegerField()
    data_snapshot = models.JSONField()
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    change_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["medicine", "version"],
                name="unique_medicine_revision",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.medicine_id} v{self.version}"


class CatalogueImportJob(UUIDModel, TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Completed with Errors"
        FAILED = "failed", "Failed"

    source = models.ForeignKey(
        CatalogueSource,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="import_jobs",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    file_key = models.CharField(max_length=500)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING)
    total_rows = models.PositiveIntegerField(default=0)
    processed_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    error_report = models.JSONField(default=list, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)


class CatalogueSubmission(UUIDModel, TimestampedModel):
    """Automated catalogue ingestion record with normalization, duplicate candidates, and review state."""

    class Status(models.TextChoices):
        RECEIVED = "received", "Received"
        PROCESSING = "processing", "Processing"
        DUPLICATE_CHECK = "duplicate_check", "Duplicate Check"
        PENDING_REVIEW = "pending_review", "Pending Review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        FAILED = "failed", "Failed"

    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="catalogue_submissions",
    )
    pharmacy = models.ForeignKey(
        "pharmacies.Pharmacy",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="catalogue_submissions",
    )
    import_job = models.ForeignKey(
        CatalogueImportJob,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="submissions",
    )
    source_type = models.CharField(max_length=30, default="pharmacy_submission")
    raw_data = models.JSONField(default=dict)
    normalized_data = models.JSONField(default=dict, blank=True)
    possible_duplicates = models.JSONField(default=list, blank=True)
    medicine = models.ForeignKey(
        Medicine,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="submissions",
    )
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.RECEIVED)
    confidence_score = models.DecimalField(max_digits=5, decimal_places=4, null=True, blank=True)
    processing_error = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["pharmacy", "status"]),
        ]

    def __str__(self) -> str:
        return f"Submission {self.id} ({self.status})"


class CatalogueReview(UUIDModel, models.Model):
    class Decision(models.TextChoices):
        APPROVED = "approved", "Approved"
        MERGED = "merged", "Merged with Existing"
        REJECTED = "rejected", "Rejected"
        CHANGES_REQUESTED = "changes_requested", "Changes Requested"

    submission = models.ForeignKey(
        CatalogueSubmission,
        on_delete=models.PROTECT,
        related_name="reviews",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalogue_reviews",
    )
    decision = models.CharField(max_length=30, choices=Decision.choices)
    linked_medicine = models.ForeignKey(
        Medicine,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
