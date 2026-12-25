import csv
from datetime import timedelta

from django.db.models import IntegerField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from common.permissions import HasStaffRole, PharmacyScopedQuerysetMixin, get_current_pharmacy
from common.responses import success_response

from .models import InventoryBatch, PharmacyInventory, StockMovement
from .serializers import (
    BatchAdjustSerializer,
    InventoryBatchSerializer,
    PharmacyInventoryPriceSerializer,
    PharmacyInventorySerializer,
    StockMovementSerializer,
)
from .services import add_batch, adjust_batch_stock


class InventoryListCreateView(PharmacyScopedQuerysetMixin, generics.ListCreateAPIView):
    queryset = PharmacyInventory.objects.select_related("medicine_variant", "medicine_variant__medicine", "tax_category").order_by("-created_at")
    serializer_class = PharmacyInventorySerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory", "accountant")
    filterset_fields = ("is_active", "allow_public_display")

    def perform_create(self, serializer):
        pharmacy = self.get_pharmacy()
        item = serializer.save(pharmacy=pharmacy)
        log_audit_event(
            action="inventory_listing_created",
            entity_type="PharmacyInventory",
            entity_id=item.id,
            actor=self.request.user,
            pharmacy=pharmacy,
            new_state={
                "medicine_variant": str(item.medicine_variant_id),
                "mrp": str(item.mrp),
                "selling_price": str(item.selling_price),
            },
            request=self.request,
        )


class InventoryDetailView(PharmacyScopedQuerysetMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = PharmacyInventory.objects.select_related("medicine_variant", "tax_category")
    serializer_class = PharmacyInventorySerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory", "accountant")


class InventoryPriceUpdateView(APIView):
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("inventory",)

    def patch(self, request, pk):
        pharmacy = get_current_pharmacy(request.user)
        item = generics.get_object_or_404(PharmacyInventory, pk=pk, pharmacy=pharmacy)
        serializer = PharmacyInventoryPriceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_mrp = serializer.validated_data.get("mrp", item.mrp)
        new_selling = serializer.validated_data["selling_price"]
        if new_selling > new_mrp:
            from common.responses import error_response

            return error_response(
                "Validation failed",
                errors={"selling_price": ["Selling price cannot exceed MRP."]},
                http_status=status.HTTP_400_BAD_REQUEST,
            )
        prev = {"mrp": str(item.mrp), "selling_price": str(item.selling_price)}
        item.mrp = new_mrp
        item.selling_price = new_selling
        item.save(update_fields=["mrp", "selling_price", "updated_at"])
        log_audit_event(
            action="inventory_price_updated",
            entity_type="PharmacyInventory",
            entity_id=item.id,
            actor=request.user,
            pharmacy=pharmacy,
            previous_state=prev,
            new_state={"mrp": str(item.mrp), "selling_price": str(item.selling_price)},
            request=request,
        )
        return success_response(data=PharmacyInventorySerializer(item).data, message="Price updated.")


class InventoryBatchListCreateView(APIView):
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory")

    def get(self, request, pk):
        pharmacy = get_current_pharmacy(request.user)
        inventory = generics.get_object_or_404(PharmacyInventory, pk=pk, pharmacy=pharmacy)
        batches = inventory.batches.all().order_by("expiry_date")
        return success_response(data=InventoryBatchSerializer(batches, many=True).data)

    def post(self, request, pk):
        pharmacy = get_current_pharmacy(request.user)
        serializer = InventoryBatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch = add_batch(
            inventory_id=pk,
            pharmacy=pharmacy,
            batch_number=serializer.validated_data["batch_number"],
            manufacturing_date=serializer.validated_data.get("manufacturing_date"),
            expiry_date=serializer.validated_data["expiry_date"],
            quantity_received=serializer.validated_data["quantity_received"],
            purchase_price=serializer.validated_data.get("purchase_price"),
            user=request.user,
            request=request,
        )
        return success_response(
            data=InventoryBatchSerializer(batch).data,
            message="Batch added successfully.",
            http_status=status.HTTP_201_CREATED,
        )


class InventoryBatchAdjustView(APIView):
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory")

    def post(self, request, pk):
        pharmacy = get_current_pharmacy(request.user)
        serializer = BatchAdjustSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch, movement = adjust_batch_stock(
            batch_id=pk,
            pharmacy=pharmacy,
            movement_type=serializer.validated_data["movement_type"],
            quantity_change=serializer.validated_data["quantity_change"],
            remarks=serializer.validated_data.get("remarks", ""),
            user=request.user,
            request=request,
        )
        return success_response(
            data={
                "batch": InventoryBatchSerializer(batch).data,
                "movement": StockMovementSerializer(movement).data,
            },
            message="Stock adjusted successfully.",
        )


class StockMovementListView(PharmacyScopedQuerysetMixin, generics.ListAPIView):
    pharmacy_filter_field = "batch__inventory__pharmacy"
    queryset = StockMovement.objects.select_related("batch", "performed_by").order_by("-created_at")
    serializer_class = StockMovementSerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory", "accountant")
    filterset_fields = ("movement_type", "batch")


class LowStockListView(APIView):
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory", "accountant")

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        today = timezone.localdate()
        items = (
            PharmacyInventory.objects.filter(pharmacy=pharmacy, is_active=True)
            .annotate(
                sellable_qty=Coalesce(
                    Sum("batches__quantity_available", filter=Q(batches__expiry_date__gt=today)),
                    Value(0),
                    output_field=IntegerField(),
                )
            )
            .select_related("medicine_variant", "tax_category")
        )
        low = [item for item in items if item.sellable_qty <= item.low_stock_threshold]
        return success_response(data=PharmacyInventorySerializer(low, many=True).data)


class ExpiringBatchListView(APIView):
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory", "accountant")

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        days = int(request.query_params.get("days", 60))
        cutoff = timezone.localdate() + timedelta(days=days)
        batches = (
            InventoryBatch.objects.filter(
                inventory__pharmacy=pharmacy,
                quantity_available__gt=0,
                expiry_date__lte=cutoff,
            )
            .select_related("inventory", "inventory__medicine_variant")
            .order_by("expiry_date")
        )
        return success_response(data=InventoryBatchSerializer(batches, many=True).data)


class InventoryExportCSVView(APIView):
    """Data export is intentionally NOT blocked by expired subscriptions."""

    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist", "inventory", "accountant")

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{pharmacy.slug}-inventory.csv"'
        writer = csv.writer(response)
        writer.writerow(["medicine_variant_id", "variant_name", "strength", "mrp", "selling_price", "purchase_price", "is_active"])
        for item in PharmacyInventory.objects.filter(pharmacy=pharmacy).select_related("medicine_variant"):
            writer.writerow([
                str(item.medicine_variant_id),
                item.medicine_variant.variant_name,
                item.medicine_variant.strength,
                str(item.mrp),
                str(item.selling_price),
                str(item.purchase_price or ""),
                item.is_active,
            ])
        return response
