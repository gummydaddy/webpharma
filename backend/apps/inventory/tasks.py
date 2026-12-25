from datetime import timedelta

from celery import shared_task
from django.db.models import IntegerField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.notifications.models import Notification

from .models import InventoryBatch, PharmacyInventory


@shared_task
def check_low_stock_and_expiry(days_ahead: int = 30) -> dict:
    """Checks all active pharmacies for low-stock listings and soon-to-expire batches."""
    today = timezone.localdate()
    cutoff = today + timedelta(days=days_ahead)

    low_stock_alerts = 0
    items = (
        PharmacyInventory.objects.filter(is_active=True)
        .select_related("pharmacy", "pharmacy__owner", "medicine_variant")
        .annotate(
            sellable_qty=Coalesce(
                Sum("batches__quantity_available", filter=Q(batches__expiry_date__gt=today)),
                Value(0),
                output_field=IntegerField(),
            )
        )
    )
    for item in items:
        if item.sellable_qty <= item.low_stock_threshold:
            exists = Notification.objects.filter(
                recipient=item.pharmacy.owner,
                notification_type="low_stock_alert",
                metadata__inventory_id=str(item.id),
                created_at__date=today,
            ).exists()
            if not exists:
                Notification.objects.create(
                    recipient=item.pharmacy.owner,
                    pharmacy=item.pharmacy,
                    channel=Notification.Channel.IN_APP,
                    notification_type="low_stock_alert",
                    title=f"Low stock: {item.medicine_variant.variant_name}",
                    body=f"Only {item.sellable_qty} sellable units remain (threshold: {item.low_stock_threshold}).",
                    metadata={"inventory_id": str(item.id), "sellable_qty": item.sellable_qty},
                )
                low_stock_alerts += 1

    expiring_batches = InventoryBatch.objects.filter(
        quantity_available__gt=0,
        expiry_date__gte=today,
        expiry_date__lte=cutoff,
    ).select_related("inventory__pharmacy__owner", "inventory__medicine_variant")

    expiry_alerts = 0
    for batch in expiring_batches:
        owner = batch.inventory.pharmacy.owner
        exists = Notification.objects.filter(
            recipient=owner,
            notification_type="batch_expiry_alert",
            metadata__batch_id=str(batch.id),
            created_at__date=today,
        ).exists()
        if not exists:
            Notification.objects.create(
                recipient=owner,
                pharmacy=batch.inventory.pharmacy,
                channel=Notification.Channel.IN_APP,
                notification_type="batch_expiry_alert",
                title=f"Batch expiring soon: {batch.batch_number}",
                body=f"{batch.inventory.medicine_variant.variant_name} batch {batch.batch_number} expires on {batch.expiry_date}.",
                metadata={"batch_id": str(batch.id), "expiry_date": str(batch.expiry_date)},
            )
            expiry_alerts += 1

    return {"low_stock_alerts": low_stock_alerts, "expiry_alerts": expiry_alerts}
