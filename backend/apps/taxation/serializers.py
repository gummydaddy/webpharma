from rest_framework import serializers

from .models import PharmacyTaxProfile, TaxCategory


class TaxCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxCategory
        fields = ("id", "hsn_code", "description", "gst_rate", "effective_from", "effective_until", "is_active")


class PharmacyTaxProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyTaxProfile
        fields = ("id", "gstin", "registration_type", "state_code", "invoice_prefix", "is_verified")
        read_only_fields = ("id", "is_verified")


class TaxCalculationRequestSerializer(serializers.Serializer):
    tax_category_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    intra_state = serializers.BooleanField(default=True)
    tax_inclusive = serializers.BooleanField(default=False)
