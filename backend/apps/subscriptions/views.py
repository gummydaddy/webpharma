import json
import os

from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from common.permissions import IsPharmacyOwner, IsPlatformAdmin, get_current_pharmacy
from common.responses import error_response, success_response

from .models import PharmacySubscription, SubscriptionPayment, SubscriptionPlan
from .serializers import (
    PharmacySubscriptionSerializer,
    SubscriptionCheckoutSerializer,
    SubscriptionPaymentSerializer,
    SubscriptionPlanSerializer,
)
from .services import (
    create_checkout_subscription,
    get_active_subscription,
    process_payment_webhook,
    verify_webhook_signature,
)


class SubscriptionPlanListView(generics.ListAPIView):
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = (AllowAny,)


class CurrentSubscriptionView(APIView):
    permission_classes = (IsPharmacyOwner,)

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        sub = get_active_subscription(pharmacy)
        if not sub:
            return success_response(data=None, message="No active subscription.")
        usage = {
            "medicines_listed": pharmacy.inventory.filter(is_active=True).count(),
            "max_medicines": sub.plan.max_medicines,
            "active_staff": pharmacy.staff_members.filter(is_active=True).count(),
            "max_staff": sub.plan.max_staff,
        }
        return success_response(
            data={"subscription": PharmacySubscriptionSerializer(sub).data, "usage": usage}
        )


class SubscriptionCheckoutView(APIView):
    permission_classes = (IsPharmacyOwner,)

    def post(self, request):
        pharmacy = get_current_pharmacy(request.user)
        serializer = SubscriptionCheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = generics.get_object_or_404(SubscriptionPlan, slug=serializer.validated_data["plan_slug"], is_active=True)
        sub = create_checkout_subscription(
            pharmacy=pharmacy,
            plan=plan,
            billing_cycle=serializer.validated_data["billing_cycle"],
        )
        return success_response(
            data=PharmacySubscriptionSerializer(sub).data,
            message="Checkout initiated. Subscription activates only after verified payment webhook.",
            http_status=status.HTTP_201_CREATED,
        )


class SubscriptionCancelView(APIView):
    permission_classes = (IsPharmacyOwner,)

    def post(self, request):
        pharmacy = get_current_pharmacy(request.user)
        sub = get_active_subscription(pharmacy)
        if not sub:
            return error_response("No active subscription to cancel.", http_status=status.HTTP_404_NOT_FOUND)
        sub.status = PharmacySubscription.Status.CANCELLED
        sub.cancelled_at = timezone.now()
        sub.save(update_fields=["status", "cancelled_at", "updated_at"])
        log_audit_event(
            action="subscription_cancelled",
            entity_type="PharmacySubscription",
            entity_id=sub.id,
            actor=request.user,
            pharmacy=pharmacy,
            request=request,
        )
        return success_response(data=PharmacySubscriptionSerializer(sub).data, message="Subscription cancelled.")


class SubscriptionPaymentListView(generics.ListAPIView):
    serializer_class = SubscriptionPaymentSerializer
    permission_classes = (IsPharmacyOwner,)

    def get_queryset(self):
        pharmacy = get_current_pharmacy(self.request.user)
        return SubscriptionPayment.objects.filter(subscription__pharmacy=pharmacy)


class PaymentWebhookView(APIView):
    """Receives signed payment-provider webhooks and processes them idempotently."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    def post(self, request):
        secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
        signature = request.headers.get("X-Webhook-Signature", "")
        if not verify_webhook_signature(raw_body=request.body, signature=signature, secret=secret):
            return error_response("Invalid webhook signature.", http_status=status.HTTP_401_UNAUTHORIZED)

        try:
            body = json.loads(request.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return error_response("Invalid JSON payload.", http_status=status.HTTP_400_BAD_REQUEST)

        event_id = body.get("event_id")
        event_type = body.get("event_type")
        if not event_id or not event_type:
            return error_response("Missing event_id or event_type.", http_status=status.HTTP_400_BAD_REQUEST)

        event, is_duplicate = process_payment_webhook(
            provider=body.get("provider", "razorpay"),
            provider_event_id=event_id,
            event_type=event_type,
            payload=body.get("payload", {}),
        )
        return success_response(
            data={"event_id": event.provider_event_id, "duplicate": is_duplicate, "processed": event.processed},
            message="Duplicate event ignored." if is_duplicate else "Webhook processed successfully.",
        )


class AdminSubscriptionListView(generics.ListAPIView):
    queryset = PharmacySubscription.objects.select_related("pharmacy", "plan").order_by("-created_at")
    serializer_class = PharmacySubscriptionSerializer
    permission_classes = (IsPlatformAdmin,)
