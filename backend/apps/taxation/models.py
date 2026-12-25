from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import TimestampedModel, UUIDModel
from common.validators import validate_gstin, validate_state_code


class TaxCategory(UUIDModel, TimestampedModel):
    """Central effective-dated GST/HSN classification."""

    hsn_code = models.CharField(max_length=10)
    description = models.CharField(max_length=255)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Tax categories"
        indexes = [
            models.Index(fields=["hsn_code", "is_active"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(gst_rate__gte=0) & Q(gst_rate__lte=100),
                name="tax_category_gst_rate_range",
            ),
        ]

    def __str__(self) -> str:
        return f"HSN {self.hsn_code} ({self.gst_rate}% GST)"


class TaxRateRevision(UUIDModel, models.Model):
    """Tracks effective-dated GST rate revisions for a tax category."""

    tax_category = models.ForeignKey(
        TaxCategory,
        on_delete=models.PROTECT,
        related_name="revisions",
    )
    previous_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    new_rate = models.DecimalField(max_digits=5, decimal_places=2)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)
    notification_reference = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-effective_from"]


class PharmacyTaxProfile(UUIDModel, TimestampedModel):
    class RegistrationType(models.TextChoices):
        UNREGISTERED = "unregistered", "Unregistered"
        REGULAR = "regular", "Regular GST"
        COMPOSITION = "composition", "Composition Scheme"

    pharmacy = models.OneToOneField(
        "pharmacies.Pharmacy",
        on_delete=models.PROTECT,
        related_name="tax_profile",
    )
    gstin = models.CharField(max_length=15, blank=True, validators=[validate_gstin])
    registration_type = models.CharField(
        max_length=30,
        choices=RegistrationType.choices,
        default=RegistrationType.UNREGISTERED,
    )
    state_code = models.CharField(max_length=2, validators=[validate_state_code])
    invoice_prefix = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"TaxProfile({self.pharmacy.pharmacy_name})"
