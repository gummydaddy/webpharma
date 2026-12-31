from django.conf import settings
from django.db import models
from django.db.models import Q

from common.models import SoftDeleteModel, TimestampedModel, UUIDModel
from common.validators import validate_indian_phone, validate_pincode, validate_state_code


class Pharmacy(UUIDModel, TimestampedModel, SoftDeleteModel):
    """Primary tenant entity representing an independent pharmacy store."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending Verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    class BusinessType(models.TextChoices):
        RETAIL = "retail", "Retail Pharmacy"
        WHOLESALE = "wholesale", "Wholesale Pharmacy"
        RETAIL_AND_WHOLESALE = "retail_wholesale", "Retail & Wholesale"
        HOSPITAL = "hospital", "Hospital Pharmacy"

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pharmacy",
    )
    pharmacy_name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, max_length=63)
    description = models.TextField(blank=True)
    logo = models.URLField(blank=True)
    cover_image = models.URLField(blank=True)
    business_type = models.CharField(
        max_length=40,
        choices=BusinessType.choices,
        default=BusinessType.RETAIL,
    )
    contact_number = models.CharField(max_length=15, validators=[validate_indian_phone])
    whatsapp_number = models.CharField(max_length=15, blank=True, validators=[validate_indian_phone])
    email = models.EmailField(blank=True)
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    state_code = models.CharField(max_length=2, validators=[validate_state_code])
    pincode = models.CharField(max_length=6, validators=[validate_pincode])
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    verification_status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    is_public = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["state_code", "district"]),
            models.Index(fields=["verification_status"]),
            models.Index(fields=["is_public"]),
            models.Index(fields=["pincode"]),
        ]

    def __str__(self) -> str:
        return self.pharmacy_name

    @property
    def is_subdomain_slug_valid(self) -> bool:
        from .slugs import is_valid_subdomain_slug

        return is_valid_subdomain_slug(self.slug)

    def clean(self):
        from django.core.exceptions import ValidationError

        from .slugs import is_valid_subdomain_slug

        super().clean()
        self.slug = (self.slug or "").strip().lower()
        if self.is_public and not is_valid_subdomain_slug(self.slug):
            raise ValidationError({"slug": "A public pharmacy slug must be a valid subdomain label."})


class PharmacyOperatingHours(UUIDModel, models.Model):
    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name="operating_hours",
    )
    weekday = models.PositiveSmallIntegerField(help_text="0=Monday through 6=Sunday")
    opens_at = models.TimeField(null=True, blank=True)
    closes_at = models.TimeField(null=True, blank=True)
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["weekday"]
        constraints = [
            models.UniqueConstraint(
                fields=["pharmacy", "weekday"],
                name="unique_pharmacy_weekday",
            ),
            models.CheckConstraint(
                condition=Q(weekday__gte=0) & Q(weekday__lte=6),
                name="valid_operating_weekday",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.pharmacy.pharmacy_name} - Day {self.weekday}"


class PharmacyHoliday(UUIDModel, models.Model):
    """Exceptional closure dates separate from weekly operating hours."""

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name="holidays",
    )
    date = models.DateField()
    reason = models.CharField(max_length=255, blank=True)
    is_closed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["pharmacy", "date"],
                name="unique_pharmacy_holiday_date",
            ),
        ]


class PharmacyStaff(UUIDModel, TimestampedModel):
    class Role(models.TextChoices):
        PHARMACIST = "pharmacist", "Pharmacist"
        INVENTORY = "inventory", "Inventory Manager"
        ACCOUNTANT = "accountant", "Accountant"
        EMPLOYEE = "employee", "Employee"

    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name="staff_members",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="staff_membership",
    )
    role = models.CharField(max_length=30, choices=Role.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["pharmacy", "role", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} ({self.role}) @ {self.pharmacy.pharmacy_name}"


class PublicStoreSettings(UUIDModel, TimestampedModel):
    """Controls what appears on a pharmacy's public /store/[slug] page."""

    pharmacy = models.OneToOneField(
        Pharmacy,
        on_delete=models.CASCADE,
        related_name="public_settings",
    )
    show_operating_hours = models.BooleanField(default=True)
    show_contact_number = models.BooleanField(default=True)
    show_whatsapp = models.BooleanField(default=True)
    show_medicine_catalogue = models.BooleanField(default=True)
    show_prices = models.BooleanField(default=False)
    qr_code_key = models.CharField(max_length=500, blank=True)

    def __str__(self) -> str:
        return f"PublicStoreSettings({self.pharmacy.slug})"
