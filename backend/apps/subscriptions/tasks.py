from celery import shared_task
from django.utils import timezone

from .models import PharmacySubscription


@shared_task
def reconcile_subscription_statuses() -> dict:
    """Transitions elapsed active/trial/past_due subscriptions cleanly."""
    now = timezone.now()

    to_past_due = PharmacySubscription.objects.filter(
        status__in=(PharmacySubscription.Status.ACTIVE, PharmacySubscription.Status.TRIAL),
        current_period_end__lt=now,
    ).update(status=PharmacySubscription.Status.PAST_DUE)

    to_expired = PharmacySubscription.objects.filter(
        status=PharmacySubscription.Status.PAST_DUE,
        grace_period_end__lt=now,
    ).update(status=PharmacySubscription.Status.EXPIRED)

    return {"moved_to_past_due": to_past_due, "moved_to_expired": to_expired}
