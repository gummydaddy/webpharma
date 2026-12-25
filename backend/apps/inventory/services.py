from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import log_audit_event
from apps.inventory.models import InventoryBatch, PharmacyInventory, StockMovement
from apps.pharmacies.models import Pharmacy


@transaction.atomic
def add_batch(
    *,
    inventory_id,
    pharmacy: Pharmacy,
    batch_number: str,
    expiry_date: date,
    quantity_received: int,
    user,
    manufacturing_date: date | None = None,
    purchase_price: Decimal | None = None,
    remarks: str = "",
    request=None,
) -> InventoryBatch:
    """Adds a stock batch and records an immutable purchase StockMovement atomically."""
    if quantity_received <= 0:
        raise ValidationError({"quantity_received": ["Quantity must be positive."]})
    if expiry_date <= timezone.localdate():
        raise ValidationError({"expiry_date": ["Cannot add an expired batch."]})
    if manufacturing_date and manufacturing_date >= expiry_date:
        raise ValidationError({"manufacturing_date": ["Manufacturing date must be before expiry date."]})

    inventory = (
        PharmacyInventory.objects.select_for_update()
        .filter(id=inventory_id, pharmacy=pharmacy)
        .first()
    )
    if inventory is None:
        raise ValidationError({"inventory": ["Inventory listing not found for this pharmacy."]})

    if InventoryBatch.objects.filter(inventory=inventory, batch_number=batch_number).exists():
        raise ValidationError({"batch_number": ["Batch number already exists for this inventory listing."]})

    batch = InventoryBatch.objects.create(
        inventory=inventory,
        batch_number=batch_number,
        manufacturing_date=manufacturing_date,
        expiry_date=expiry_date,
        quantity_received=quantity_received,
        quantity_available=quantity_received,
        purchase_price=purchase_price,
    )
    StockMovement.objects.create(
        batch=batch,
        movement_type=StockMovement.MovementType.PURCHASE,
        quantity_change=quantity_received,
        remarks=remarks or f"Initial receipt for batch {batch_number}",
        performed_by=user,
    )
    inventory.last_stock_updated_at = timezone.now()
    inventory.save(update_fields=["last_stock_updated_at"])

    log_audit_event(
        action="inventory_batch_added",
        entity_type="InventoryBatch",
        entity_id=batch.id,
        actor=user,
        pharmacy=pharmacy,
        new_state={"batch_number": batch_number, "quantity_received": quantity_received, "expiry_date": str(expiry_date)},
        request=request,
    )
    return batch


@transaction.atomic
def adjust_batch_stock(
    *,
    batch_id,
    pharmacy: Pharmacy,
    movement_type: str,
    quantity_change: int,
    user,
    remarks: str = "",
    reference_type: str = "",
    reference_id=None,
    request=None,
) -> tuple[InventoryBatch, StockMovement]:
    """Adjusts batch stock with row locking to prevent concurrent overselling."""
    if quantity_change == 0:
        raise ValidationError({"quantity_change": ["Quantity change cannot be zero."]})

    batch = (
        InventoryBatch.objects.select_for_update()
        .select_related("inventory")
        .filter(id=batch_id, inventory__pharmacy=pharmacy)
        .first()
    )
    if batch is None:
        raise ValidationError({"batch": ["Batch not found for this pharmacy."]})

    new_available = batch.quantity_available + quantity_change
    if new_available < 0:
        raise ValidationError({"quantity_change": ["Insufficient stock. Stock cannot go negative."]})

    prev_available = batch.quantity_available
    batch.quantity_available = new_available
    # Keep CheckConstraint satisfied when positive adjustments exceed original received count
    if new_available > batch.quantity_received:
        batch.quantity_received = new_available
    batch.save(update_fields=["quantity_available", "quantity_received", "updated_at"])

    movement = StockMovement.objects.create(
        batch=batch,
        movement_type=movement_type,
        quantity_change=quantity_change,
        reference_type=reference_type,
        reference_id=reference_id,
        remarks=remarks,
        performed_by=user,
    )
    batch.inventory.last_stock_updated_at = timezone.now()
    batch.inventory.save(update_fields=["last_stock_updated_at"])

    log_audit_event(
        action="inventory_stock_adjusted",
        entity_type="InventoryBatch",
        entity_id=batch.id,
        actor=user,
        pharmacy=pharmacy,
        previous_state={"quantity_available": prev_available},
        new_state={"quantity_available": new_available, "movement_type": movement_type, "quantity_change": quantity_change},
        request=request,
    )
    return batch, movement


def get_sellable_stock(inventory: PharmacyInventory) -> int:
    """Returns sum of available units excluding expired batches."""
    today = timezone.localdate()
    result = inventory.batches.filter(expiry_date__gt=today).aggregate(total=Sum("quantity_available"))
    return result["total"] or 0


def allocate_batches_fefo(inventory: PharmacyInventory, quantity: int) -> list[tuple[InventoryBatch, int]]:
    """Computes First-Expiry-First-Out batch allocations across non-expired stock."""
    if quantity <= 0:
        raise ValueError("Allocation quantity must be positive.")
    today = timezone.localdate()
    batches = (
        inventory.batches.filter(expiry_date__gt=today, quantity_available__gt=0)
        .order_by("expiry_date", "created_at")
    )
    remaining = quantity
    plan: list[tuple[InventoryBatch, int]] = []
    for batch in batches:
        take = min(batch.quantity_available, remaining)
        plan.append((batch, take))
        remaining -= take
        if remaining == 0:
            break
    if remaining > 0:
        raise ValidationError({"quantity": [f"Insufficient unexpired stock to allocate {quantity} units."]})
    return plan
