from rest_framework import serializers

from apps.manufacturers.models import Manufacturer

from .models import CatalogueSubmission, Medicine, MedicineCategory, MedicineVariant


class ManufacturerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manufacturer
        fields = ("id", "name", "country", "website")


class MedicineCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicineCategory
        fields = ("id", "name", "slug", "parent")


class MedicineVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicineVariant
        fields = (
            "id",
            "medicine",
            "variant_name",
            "strength",
            "dosage_form",
            "route",
            "pack_size",
            "pack_unit",
            "barcode",
            "hsn_code",
            "is_active",
        )


class MedicineSerializer(serializers.ModelSerializer):
    manufacturer_name = serializers.CharField(source="manufacturer.name", read_only=True, default=None)
    category_name = serializers.CharField(source="category.name", read_only=True)
    variants = MedicineVariantSerializer(many=True, read_only=True)

    class Meta:
        model = Medicine
        fields = (
            "id",
            "brand_name",
            "generic_name",
            "description",
            "manufacturer",
            "manufacturer_name",
            "dosage_form",
            "composition",
            "category",
            "category_name",
            "primary_image",
            "prescription_classification",
            "catalogue_status",
            "variants",
        )


class CatalogueSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CatalogueSubmission
        fields = (
            "id",
            "source_type",
            "raw_data",
            "normalized_data",
            "possible_duplicates",
            "medicine",
            "status",
            "confidence_score",
            "processing_error",
            "created_at",
            "processed_at",
        )
        read_only_fields = (
            "id",
            "normalized_data",
            "possible_duplicates",
            "medicine",
            "status",
            "confidence_score",
            "processing_error",
            "created_at",
            "processed_at",
        )
