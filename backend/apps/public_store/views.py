import io

import qrcode
import qrcode.image.svg
from django.conf import settings
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.inventory.models import PharmacyInventory
from apps.pharmacies.models import Pharmacy
from common.responses import success_response


def build_public_store_url(slug: str) -> str:
    """Canonical public storefront URL, preferring a per-pharmacy subdomain."""
    root_domain = (getattr(settings, "PUBLIC_STORE_ROOT_DOMAIN", "") or "").strip().strip(".").lower()
    if root_domain:
        return f"https://{slug}.{root_domain}/"
    base_url = (getattr(settings, "PUBLIC_STORE_BASE_URL", "") or "").strip().rstrip("/")
    if base_url:
        return f"{base_url}/store/{slug}/"
    return f"/store/{slug}/"


class PublicStoreProfileView(APIView):
    """Public pharmacy storefront — never exposes purchase price or private legal documents."""

    permission_classes = (AllowAny,)

    def get(self, request, slug: str):
        pharmacy = generics.get_object_or_404(Pharmacy, slug=slug, is_public=True)
        settings_obj = getattr(pharmacy, "public_settings", None)
        data = {
            "pharmacy_name": pharmacy.pharmacy_name,
            "slug": pharmacy.slug,
            "description": pharmacy.description,
            "logo": pharmacy.logo,
            "cover_image": pharmacy.cover_image,
            "city": pharmacy.city,
            "district": pharmacy.district,
            "state_code": pharmacy.state_code,
            "pincode": pharmacy.pincode,
            "is_verified": pharmacy.verification_status == Pharmacy.Status.VERIFIED,
            "contact_number": pharmacy.contact_number if (not settings_obj or settings_obj.show_contact_number) else None,
            "whatsapp_number": pharmacy.whatsapp_number if (not settings_obj or settings_obj.show_whatsapp) else None,
        }
        return success_response(data=data)


class PublicStoreMedicinesView(APIView):
    """Publicly visible medicines for a pharmacy (excludes purchase_price and internal stock data)."""

    permission_classes = (AllowAny,)

    def get(self, request, slug: str):
        pharmacy = generics.get_object_or_404(Pharmacy, slug=slug, is_public=True)
        settings_obj = getattr(pharmacy, "public_settings", None)
        if settings_obj and not settings_obj.show_medicine_catalogue:
            return success_response(data=[])
        show_prices = bool(settings_obj and settings_obj.show_prices)

        items = (
            PharmacyInventory.objects.filter(
                pharmacy=pharmacy,
                is_active=True,
                allow_public_display=True,
            )
            .select_related("medicine_variant", "medicine_variant__medicine")
            .order_by("medicine_variant__variant_name")
        )
        results = []
        for item in items:
            entry = {
                "variant_id": str(item.medicine_variant_id),
                "brand_name": item.medicine_variant.medicine.brand_name,
                "generic_name": item.medicine_variant.medicine.generic_name,
                "variant_name": item.medicine_variant.variant_name,
                "strength": item.medicine_variant.strength,
                "dosage_form": item.medicine_variant.dosage_form,
            }
            if show_prices:
                entry["mrp"] = str(item.mrp)
                entry["selling_price"] = str(item.selling_price)
            results.append(entry)
        return success_response(data=results)


class PublicStoreQRCodeView(APIView):
    """Generates an SVG QR code pointing to the pharmacy's public store URL."""

    permission_classes = (AllowAny,)

    def get(self, request, slug: str):
        pharmacy = generics.get_object_or_404(Pharmacy, slug=slug, is_public=True)
        store_url = build_public_store_url(pharmacy.slug)
        img = qrcode.make(store_url, image_factory=qrcode.image.svg.SvgPathImage)
        buf = io.BytesIO()
        img.save(buf)
        return HttpResponse(buf.getvalue(), content_type="image/svg+xml")
