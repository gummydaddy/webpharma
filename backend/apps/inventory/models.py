from django.conf import settings
from django.db import models
from django.db.models import F, Q

from common.models import SoftDeleteModel, TimestampedModel, UUIDModel


class PharmacyInventory(UUIDModel, TimestampedModel, SoftDeleteModel):
    """Layer 2: Pharmacy-specific listing linking a shared MedicineVariant to private pricing."""

    pharmacy = models.ForeignKey(
        "pharmacies.Pharmacy",
        on_delete=models.PROTECT,
        related_name="inventory",
    )
    medicine_variant = models.ForeignKey(
        "medicine_catalog.MedicineVariant",
        on_delete=models.PROTECT,
        related_name="pharmacy_listings",
    )
    mrp = models.DecimalField(max_digits=12, decimal_places=2)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2)
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_category = models.ForeignKey(
        "taxation.TaxCategory",
        on_delete=models.PROTECT,
        related_name="inventory_items",
    )
    low_stock_threshold = models.PositiveIntegerField(default=10)
    is_active = models.BooleanField(default=True)
    allow_public_display = models.BooleanField(default=True)
    last_stock_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["pharmacy", "medicine_variant"],
                name="unique_pharmacy_medicine_listing",
            ),
            models.CheckConstraint(
                condition=Q(selling_price__gte=0),
                name="inventory_selling_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(mrp__gte=0),
                name="inventory_mrp_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(purchase_price__isnull=True) | Q(purchase_price__gte=0),
                name="inventory_purchase_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(discount_percentage__gte=0) & Q(discount_percentage__lte=100),
                name="inventory_discount_percentage_range",
            ),
        ]
        indexes = [
            models.Index(fields=["pharmacy", "is_active"]),
            models.Index(fields=["medicine_variant", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.pharmacy.pharmacy_name} -> {self.medicine_variant.variant_name}"


class InventoryBatch(UUIDModel, TimestampedModel):
    """Layer 3: Batch-level stock tracking for FEFO allocation and expiry control."""

    inventory = models.ForeignKey(
        PharmacyInventory,
        on_delete=models.PROTECT,
        related_name="batches",
    )
    batch_number = models.CharField(max_length=100)
    manufacturing_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField()
    quantity_received = models.PositiveIntegerField()
    quantity_available = models.PositiveIntegerField()
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["inventory", "batch_number"],
                name="unique_inventory_batch_number",
            ),
            models.CheckConstraint(
                condition=Q(quantity_available__lte=F("quantity_received")),
                name="batch_available_not_above_received",
            ),
        ]
        indexes = [
            models.Index(fields=["inventory", "expiry_date"]),
            models.Index(fields=["batch_number"]),
        ]

    def __str__(self) -> str:
        return f"Batch {self.batch_number} ({self.quantity_available}/{self.quantity_received})"


class StockMovement(UUIDModel, models.Model):
    """Immutable append-only ledger of every stock change."""

    class MovementType(models.TextChoices):
        PURCHASE = "purchase", "Purchase"
        SALE = "sale", "Sale"
        ADJUSTMENT_IN = "adjustment_in", "Adjustment In"
        ADJUSTMENT_OUT = "adjustment_out", "Adjustment Out"
        RETURN = "return", "Return"
        DAMAGE = "damage", "Damaged"
        EXPIRY = "expiry", "Expired"
        TRANSFER = "transfer", "Transfer"

    batch = models.ForeignKey(
        InventoryBatch,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    movement_type = models.CharField(max_length=30, choices=MovementType.choices)
    quantity_change = models.IntegerField()
    reference_type = models.CharField(max_length=50, blank=True)
    reference_id = models.UUIDField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(quantity_change=0),
                name="stock_movement_nonzero_quantity",
            ),
        ]
        indexes = [
            models.Index(fields=["batch", "created_at"]),
            models.Index(fields=["movement_type", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.movement_type}: {self.quantity_change:+d} on {self.batch.batch_number}"
