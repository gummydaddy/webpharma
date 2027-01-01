from rest_framework import serializers

from apps.pharmacies.models import Pharmacy, PublicStoreSettings


class PublicStoreListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for pharmacy directory listings."""
    distance_km = serializers.FloatField(read_only=True, required=False)
    is_open_now = serializers.BooleanField(read_only=True, required=False)

    class Meta:
        model = Pharmacy
        fields = (
            "id",
            "pharmacy_name",
            "slug",
            "description",
            "logo",
            "cover_image",
            "city",
            "district",
            "state_code",
            "pincode",
            "latitude",
            "longitude",
            "verification_status",
            "business_type",
            "distance_km",
            "is_open_now",
        )


class PublicStoreDetailSerializer(serializers.ModelSerializer):
    """Full serializer for public pharmacy profile page."""
    operating_hours = serializers.SerializerMethodField()
    public_settings = serializers.SerializerMethodField()
    is_verified = serializers.SerializerMethodField()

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
            "is_verified",
            "operating_hours",
            "public_settings",
        )

    def get_is_verified(self, obj):
        return obj.verification_status == Pharmacy.Status.VERIFIED

    def get_operating_hours(self, obj):
        hours = obj.operating_hours.all().order_by("weekday")
        return [
            {
                "weekday": h.weekday,
                "opens_at": h.opens_at.strftime("%H:%M") if h.opens_at else None,
                "closes_at": h.closes_at.strftime("%H:%M") if h.closes_at else None,
                "is_closed": h.is_closed,
            }
            for h in hours
        ]

    def get_public_settings(self, obj):
        settings_obj = getattr(obj, "public_settings", None)
        if not settings_obj:
            return {}
        return {
            "show_operating_hours": settings_obj.show_operating_hours,
            "show_contact_number": settings_obj.show_contact_number,
            "show_whatsapp": settings_obj.show_whatsapp,
            "show_medicine_catalogue": settings_obj.show_medicine_catalogue,
            "show_prices": settings_obj.show_prices,
        }


class PublicStoreSettingsSerializer(serializers.ModelSerializer):
    """Serializer for pharmacy owner to manage public store settings."""

    class Meta:
        model = PublicStoreSettings
        fields = (
            "show_operating_hours",
            "show_contact_number",
            "show_whatsapp",
            "show_medicine_catalogue",
            "show_prices",
        )