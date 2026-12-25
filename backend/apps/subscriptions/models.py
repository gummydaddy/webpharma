from django.db import models
from django.db.models import Q

from common.models import TimestampedModel, UUIDModel


class SubscriptionPlan(UUIDModel, TimestampedModel):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2)
    annual_price = models.DecimalField(max_digits=10, decimal_places=2)
    max_medicines = models.PositiveIntegerField(default=100)
    max_staff = models.PositiveIntegerField(default=1)
    features = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["monthly_price"]
        constraints = [
            models.CheckConstraint(
                condition=Q(monthly_price__gte=0) & Q(annual_price__gte=0),
                name="subscription_plan_prices_nonnegative",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class PharmacySubscription(UUIDModel, TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        TRIAL = "trial", "Trial"
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past Due"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"
        SUSPENDED = "suspended", "Suspended"

    class BillingCycle(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        ANNUAL = "annual", "Annual"

    pharmacy = models.ForeignKey(
        "pharmacies.Pharmacy",
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.PROTECT,
        related_name="subscriptions",
    )
    billing_cycle = models.CharField(max_length=20, choices=BillingCycle.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    start_date = models.DateTimeField(null=True, blank=True)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    grace_period_end = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    provider_subscription_id = models.CharField(max_length=255, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["pharmacy", "status"]),
            models.Index(fields=["current_period_end"]),
        ]

    def __str__(self) -> str:
        return f"{self.pharmacy.pharmacy_name} - {self.plan.name} ({self.status})"


class SubscriptionPayment(UUIDModel, models.Model):
    subscription = models.ForeignKey(
        PharmacySubscription,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    provider_payment_id = models.CharField(max_length=255, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=30)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name="subscription_payment_amount_nonnegative",
            ),
        ]

    def __str__(self) -> str:
        return f"Payment {self.provider_payment_id} ({self.currency} {self.amount})"


class SubscriptionEvent(UUIDModel, models.Model):
    """Stores payment-provider webhook events for idempotent processing."""

    provider = models.CharField(max_length=50, default="razorpay")
    provider_event_id = models.CharField(max_length=255, unique=True)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    processing_error = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["event_type", "processed"]),
        ]

    def __str__(self) -> str:
        return f"{self.provider}:{self.event_type} ({self.provider_event_id})"
