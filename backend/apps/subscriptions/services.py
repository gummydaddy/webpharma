import hashlib
import hmac
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import (
    PharmacySubscription,
    SubscriptionEvent,
    SubscriptionPayment,
    SubscriptionPlan,
)


def get_active_subscription(pharmacy: Pharmacy) -> PharmacySubscription | None:
    """Returns current active, trial, or within-grace-period subscription."""
    now = timezone.now()
    return (
        PharmacySubscription.objects.filter(pharmacy=pharmacy)
        .filter(
            Q(status__in=(PharmacySubscription.Status.ACTIVE, PharmacySubscription.Status.TRIAL))
            & (Q(current_period_end__isnull=True) | Q(current_period_end__gt=now))
            | Q(status=PharmacySubscription.Status.PAST_DUE, grace_period_end__gt=now)
        )
        .select_related("plan")
        .order_by("-created_at")
        .first()
    )


def has_active_entitlement(pharmacy: Pharmacy) -> bool:
    return get_active_subscription(pharmacy) is not None


def verify_webhook_signature(*, raw_body: bytes, signature: str, secret: str) -> bool:
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@transaction.atomic
def process_payment_webhook(
    *,
    provider: str,
    provider_event_id: str,
    event_type: str,
    payload: dict,
) -> tuple[SubscriptionEvent, bool]:
    """Idempotently processes a verified payment provider webhook event.

    Returns (event, is_duplicate).
    """
    existing = SubscriptionEvent.objects.filter(provider_event_id=provider_event_id).first()
    if existing:
        return existing, True

    event = SubscriptionEvent.objects.create(
        provider=provider,
        provider_event_id=provider_event_id,
        event_type=event_type,
        payload=payload,
    )

    if event_type == "payment.captured":
        sub_id = payload.get("subscription_id")
        payment_id = payload.get("provider_payment_id")
        amount = payload.get("amount", "0.00")
        sub = PharmacySubscription.objects.select_for_update().filter(id=sub_id).first()
        if sub and payment_id and not SubscriptionPayment.objects.filter(provider_payment_id=payment_id).exists():
            now = timezone.now()
            SubscriptionPayment.objects.create(
                subscription=sub,
                provider_payment_id=payment_id,
                amount=Decimal(str(amount)),
                currency=payload.get("currency", "INR"),
                status="captured",
                paid_at=now,
            )
            days = 365 if sub.billing_cycle == PharmacySubscription.BillingCycle.ANNUAL else 30
            sub.status = PharmacySubscription.Status.ACTIVE
            sub.start_date = sub.start_date or now
            sub.current_period_start = now
            sub.current_period_end = now + timedelta(days=days)
            sub.grace_period_end = sub.current_period_end + timedelta(days=7)
            sub.save(
                update_fields=[
                    "status",
                    "start_date",
                    "current_period_start",
                    "current_period_end",
                    "grace_period_end",
                    "updated_at",
                ]
            )
            log_audit_event(
                action="subscription_activated",
                entity_type="PharmacySubscription",
                entity_id=sub.id,
                pharmacy=sub.pharmacy,
                new_state={"status": sub.status, "payment_id": payment_id},
            )

    event.processed = True
    event.processed_at = timezone.now()
    event.save(update_fields=["processed", "processed_at"])
    return event, False


def create_checkout_subscription(
    *,
    pharmacy: Pharmacy,
    plan: SubscriptionPlan,
    billing_cycle: str,
) -> PharmacySubscription:
    """Creates a pending subscription awaiting verified webhook confirmation."""
    return PharmacySubscription.objects.create(
        pharmacy=pharmacy,
        plan=plan,
        billing_cycle=billing_cycle,
        status=PharmacySubscription.Status.PENDING,
    )
