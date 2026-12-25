from rest_framework import serializers

from .models import PharmacySubscription, SubscriptionPayment, SubscriptionPlan


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "monthly_price",
            "annual_price",
            "max_medicines",
            "max_staff",
            "features",
        )


class PharmacySubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)

    class Meta:
        model = PharmacySubscription
        fields = (
            "id",
            "plan",
            "billing_cycle",
            "status",
            "start_date",
            "current_period_start",
            "current_period_end",
            "grace_period_end",
            "cancelled_at",
            "created_at",
        )


class SubscriptionCheckoutSerializer(serializers.Serializer):
    plan_slug = serializers.SlugField()
    billing_cycle = serializers.ChoiceField(choices=PharmacySubscription.BillingCycle.choices)


class SubscriptionPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPayment
        fields = ("id", "provider_payment_id", "amount", "currency", "status", "paid_at", "created_at")
