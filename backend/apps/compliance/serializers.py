from rest_framework import serializers

from .models import ComplianceRequirement, PharmacyDocument, RegisteredPharmacist


class ComplianceRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplianceRequirement
        fields = (
            "id",
            "jurisdiction_level",
            "state_code",
            "business_type",
            "document_type",
            "is_mandatory",
            "requires_expiry",
            "public_visibility",
            "effective_from",
            "effective_until",
            "rule_reference",
            "notes",
        )


class PharmacyDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyDocument
        fields = (
            "id",
            "document_type",
            "document_number",
            "issuing_authority",
            "issue_date",
            "expiry_date",
            "file_key",
            "verification_status",
            "rejection_reason",
            "verified_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "verification_status", "rejection_reason", "verified_at", "created_at", "updated_at")


class RegisteredPharmacistSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegisteredPharmacist
        fields = (
            "id",
            "full_name",
            "registration_number",
            "registration_state",
            "qualification",
            "registration_valid_until",
            "verification_status",
            "certificate_document",
            "created_at",
        )
        read_only_fields = ("id", "verification_status", "created_at")


class AdminDocumentDecisionSerializer(serializers.Serializer):
    rejection_reason = serializers.CharField(required=False, allow_blank=True)
