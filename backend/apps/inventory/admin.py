from django.contrib import admin

from .models import InventoryBatch, PharmacyInventory, StockMovement


@admin.register(PharmacyInventory)
class PharmacyInventoryAdmin(admin.ModelAdmin):
    list_display = ("pharmacy", "medicine_variant", "mrp", "selling_price", "is_active", "allow_public_display")
    list_filter = ("is_active", "allow_public_display")
    search_fields = ("pharmacy__pharmacy_name", "medicine_variant__variant_name")


@admin.register(InventoryBatch)
class InventoryBatchAdmin(admin.ModelAdmin):
    list_display = ("batch_number", "inventory", "expiry_date", "quantity_received", "quantity_available")
    list_filter = ("expiry_date",)
    search_fields = ("batch_number",)


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("batch", "movement_type", "quantity_change", "performed_by", "created_at")
    list_filter = ("movement_type",)
    readonly_fields = ("batch", "movement_type", "quantity_change", "reference_type", "reference_id", "remarks", "performed_by", "created_at")
