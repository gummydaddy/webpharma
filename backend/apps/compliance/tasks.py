from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.notifications.models import Notification

from .models import PharmacyDocument


@shared_task
def check_expiring_documents(days_ahead: int = 30) -> dict:
    """Marks expired documents and creates in-app expiry alerts idempotently."""
    today = timezone.localdate()
    cutoff = today + timedelta(days=days_ahead)

    expired_qs = PharmacyDocument.objects.filter(
        expiry_date__lt=today,
        verification_status=PharmacyDocument.Status.VERIFIED,
    )
    expired_count = expired_qs.update(verification_status=PharmacyDocument.Status.EXPIRED)

    expiring_docs = PharmacyDocument.objects.filter(
        expiry_date__gte=today,
        expiry_date__lte=cutoff,
        verification_status=PharmacyDocument.Status.VERIFIED,
    ).select_related("pharmacy", "pharmacy__owner")

    alerts_created = 0
    for doc in expiring_docs:
        already_sent = Notification.objects.filter(
            recipient=doc.pharmacy.owner,
            notification_type="document_expiry_alert",
            metadata__document_id=str(doc.id),
            created_at__date=today,
        ).exists()
        if already_sent:
            continue
        Notification.objects.create(
            recipient=doc.pharmacy.owner,
            pharmacy=doc.pharmacy,
            channel=Notification.Channel.IN_APP,
            notification_type="document_expiry_alert",
            title=f"Document expiring soon: {doc.get_document_type_display()}",
            body=f"Your {doc.get_document_type_display()} expires on {doc.expiry_date}. Please upload a renewal.",
            metadata={"document_id": str(doc.id), "expiry_date": str(doc.expiry_date)},
        )
        alerts_created += 1

    return {"expired_marked": expired_count, "alerts_created": alerts_created}
