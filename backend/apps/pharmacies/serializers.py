from rest_framework import serializers

from .models import Pharmacy, PharmacyHoliday, PharmacyOperatingHours, PharmacyStaff, PublicStoreSettings


class PharmacySerializer(serializers.ModelSerializer):
    class Meta:
        model = Pharmacy
        fields = (
            "id",
            "pharmacy_name",
            "slug",
            "description",
            "logo",
            "cover_image",
            "business_type",
            "contact_number",
            "whatsapp_number",
            "email",
            "address_line_1",
            "address_line_2",
            "city",
            "district",
            "state_code",
            "pincode",
            "latitude",
            "longitude",
            "verification_status",
            "is_public",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "slug", "verification_status", "created_at", "updated_at")


class PharmacyLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pharmacy
        fields = ("address_line_1", "address_line_2", "city", "district", "state_code", "pincode", "latitude", "longitude")


class PharmacyOperatingHoursSerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyOperatingHours
        fields = ("id", "weekday", "opens_at", "closes_at", "is_closed")


class PharmacyHolidaySerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyHoliday
        fields = ("id", "date", "reason", "is_closed")


class PharmacyStaffSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = PharmacyStaff
        fields = ("id", "user", "user_email", "role", "is_active", "created_at")
        read_only_fields = ("id", "created_at")


class PublicStoreSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicStoreSettings
        fields = (
            "show_operating_hours",
            "show_contact_number",
            "show_whatsapp",
            "show_medicine_catalogue",
            "show_prices",
        )
