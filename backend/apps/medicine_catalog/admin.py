from django.contrib import admin

from .models import (
    ActiveIngredient,
    CatalogueImportJob,
    CatalogueReview,
    CatalogueSource,
    CatalogueSubmission,
    Medicine,
    MedicineBarcode,
    MedicineCategory,
    MedicineImage,
    MedicineIngredient,
    MedicineRevision,
    MedicineVariant,
)


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ("brand_name", "generic_name", "manufacturer", "dosage_form", "catalogue_status", "is_active")
    list_filter = ("catalogue_status", "is_active", "dosage_form", "category")
    search_fields = ("brand_name", "generic_name", "normalized_brand_name", "normalized_generic_name")


@admin.register(MedicineVariant)
class MedicineVariantAdmin(admin.ModelAdmin):
    list_display = ("variant_name", "medicine", "strength", "dosage_form", "pack_size", "barcode", "is_active")
    search_fields = ("variant_name", "barcode", "hsn_code")


admin.site.register(MedicineCategory)
admin.site.register(ActiveIngredient)
admin.site.register(CatalogueSource)
admin.site.register(MedicineIngredient)
admin.site.register(MedicineBarcode)
admin.site.register(MedicineImage)
admin.site.register(MedicineRevision)
admin.site.register(CatalogueImportJob)
admin.site.register(CatalogueSubmission)
admin.site.register(CatalogueReview)
