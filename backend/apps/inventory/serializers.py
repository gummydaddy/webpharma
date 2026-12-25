from rest_framework import serializers

from apps.medicine_catalog.serializers import MedicineVariantSerializer

from .models import InventoryBatch, PharmacyInventory, StockMovement
from .services import get_sellable_stock


class InventoryBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryBatch
        fields = (
            "id",
            "inventory",
            "batch_number",
            "manufacturing_date",
            "expiry_date",
            "quantity_received",
            "quantity_available",
            "purchase_price",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "inventory", "quantity_available", "created_at", "updated_at")


class BatchAdjustSerializer(serializers.Serializer):
    movement_type = serializers.ChoiceField(choices=StockMovement.MovementType.choices)
    quantity_change = serializers.IntegerField()
    remarks = serializers.CharField(required=False, allow_blank=True, default="")


class StockMovementSerializer(serializers.ModelSerializer):
    batch_number = serializers.CharField(source="batch.batch_number", read_only=True)
    performed_by_email = serializers.EmailField(source="performed_by.email", read_only=True)

    class Meta:
        model = StockMovement
        fields = (
            "id",
            "batch",
            "batch_number",
            "movement_type",
            "quantity_change",
            "reference_type",
            "reference_id",
            "remarks",
            "performed_by_email",
            "created_at",
        )


class PharmacyInventorySerializer(serializers.ModelSerializer):
    variant = MedicineVariantSerializer(source="medicine_variant", read_only=True)
    available_stock = serializers.SerializerMethodField()

    class Meta:
        model = PharmacyInventory
        fields = (
            "id",
            "medicine_variant",
            "variant",
            "mrp",
            "selling_price",
            "purchase_price",
            "discount_percentage",
            "tax_category",
            "low_stock_threshold",
            "is_active",
            "allow_public_display",
            "available_stock",
            "last_stock_updated_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "available_stock", "last_stock_updated_at", "created_at", "updated_at")

    def get_available_stock(self, obj) -> int:
        return get_sellable_stock(obj)

    def validate(self, attrs):
        mrp = attrs.get("mrp", getattr(self.instance, "mrp", None))
        selling_price = attrs.get("selling_price", getattr(self.instance, "selling_price", None))
        if mrp is not None and selling_price is not None and selling_price > mrp:
            raise serializers.ValidationError({"selling_price": ["Selling price cannot exceed MRP."]})
        return attrs


class PharmacyInventoryPriceSerializer(serializers.Serializer):
    mrp = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False)
    selling_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
