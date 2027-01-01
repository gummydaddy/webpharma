import io
import math

import qrcode
import qrcode.image.svg
from django.conf import settings
<<<<<<< Updated upstream
=======
from django.db.models import Q
>>>>>>> Stashed changes
from django.http import HttpResponse
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.inventory.models import PharmacyInventory
from apps.pharmacies.models import Pharmacy
from common.permissions import HasPharmacyAccess, IsPharmacyOwner
from common.responses import success_response

from .serializers import (
    PublicStoreDetailSerializer,
    PublicStoreListSerializer,
    PublicStoreSettingsSerializer,
)


def build_public_store_url(slug: str) -> str:
    """Canonical public storefront URL, preferring a per-pharmacy subdomain."""
    root_domain = (getattr(settings, "PUBLIC_STORE_ROOT_DOMAIN", "") or "").strip().strip(".").lower()
    if root_domain:
        return f"https://{slug}.{root_domain}/"
    base_url = (getattr(settings, "PUBLIC_STORE_BASE_URL", "") or "").strip().rstrip("/")
    if base_url:
        return f"{base_url}/store/{slug}/"
    return f"/store/{slug}/"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two points in kilometers."""
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


class PublicStoreListView(APIView):
    """Public pharmacy directory with search, filters, and distance sorting."""

    permission_classes = (AllowAny,)

    def get(self, request):
        queryset = Pharmacy.objects.filter(is_public=True, verification_status=Pharmacy.Status.VERIFIED)

        # Text search
        q = request.query_params.get("q", "").strip()
        if q:
            queryset = queryset.filter(
                Q(pharmacy_name__icontains=q)
                | Q(city__icontains=q)
                | Q(district__icontains=q)
                | Q(description__icontains=q)
            )

        # Location filters
        city = request.query_params.get("city", "").strip()
        if city:
            queryset = queryset.filter(city__iexact=city)

        district = request.query_params.get("district", "").strip()
        if district:
            queryset = queryset.filter(district__iexact=district)

        state_code = request.query_params.get("state_code", "").strip()
        if state_code:
            queryset = queryset.filter(state_code=state_code)

        pincode = request.query_params.get("pincode", "").strip()
        if pincode:
            queryset = queryset.filter(pincode=pincode)

        # Distance filtering (requires lat/lng)
        lat = request.query_params.get("lat")
        lng = request.query_params.get("lng")
        radius_km = request.query_params.get("radius_km")

        user_lat = user_lng = None
        if lat and lng:
            try:
                user_lat = float(lat)
                user_lng = float(lng)
            except ValueError:
                pass

        # Open now filter (simplified - checks if any hours exist for current weekday)
        open_now = request.query_params.get("open_now", "").lower() == "true"
        if open_now:
            from django.utils import timezone
            now = timezone.now()
            weekday = now.weekday()  # 0=Monday
            current_time = now.time()
            queryset = queryset.filter(
                operating_hours__weekday=weekday,
                operating_hours__is_closed=False,
                operating_hours__opens_at__lte=current_time,
                operating_hours__closes_at__gte=current_time,
            ).distinct()

        # Annotate distance if user location provided
        pharmacies = list(queryset.select_related("public_settings").prefetch_related("operating_hours"))
        if user_lat is not None and user_lng is not None:
            for p in pharmacies:
                if p.latitude is not None and p.longitude is not None:
                    p.distance_km = round(
                        haversine_km(user_lat, user_lng, float(p.latitude), float(p.longitude)), 2
                    )
                    # Check if open now for this pharmacy
                    if open_now:
                        from django.utils import timezone
                        now = timezone.now()
                        weekday = now.weekday()
                        current_time = now.time()
                        p.is_open_now = p.operating_hours.filter(
                            weekday=weekday,
                            is_closed=False,
                            opens_at__lte=current_time,
                            closes_at__gte=current_time,
                        ).exists()
                    else:
                        p.is_open_now = None
                else:
                    p.distance_km = None
                    p.is_open_now = None

            # Filter by radius if specified
            if radius_km:
                try:
                    radius = float(radius_km)
                    pharmacies = [p for p in pharmacies if p.distance_km is not None and p.distance_km <= radius]
                except ValueError:
                    pass

            # Sort by distance
            pharmacies.sort(key=lambda p: p.distance_km if p.distance_km is not None else float("inf"))

        # Pagination
        page = int(request.query_params.get("page", 1))
        page_size = min(int(request.query_params.get("page_size", 20)), 100)
        start = (page - 1) * page_size
        end = start + page_size
        total = len(pharmacies)
        results = pharmacies[start:end]

        serializer = PublicStoreListSerializer(results, many=True)
        return success_response(
            data=serializer.data,
            meta={
                "count": total,
                "page": page,
                "page_size": page_size,
                "total_pages": math.ceil(total / page_size) if page_size else 1,
            },
        )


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
        pharmacy = generics.get_object_or_404(
            Pharmacy.objects.select_related("public_settings").prefetch_related("operating_hours"),
            slug=slug,
            is_public=True,
        )
        serializer = PublicStoreDetailSerializer(pharmacy)
        return success_response(data=serializer.data)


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
    """Generates an SVG/PNG QR code pointing to the pharmacy's public store URL."""

    permission_classes = (AllowAny,)

    def get(self, request, slug: str):
        pharmacy = generics.get_object_or_404(Pharmacy, slug=slug, is_public=True)
        store_url = build_public_store_url(pharmacy.slug)
<<<<<<< Updated upstream
=======
        fmt = request.query_params.get("format", "svg").lower()
        if fmt == "png":
            img = qrcode.make(store_url)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return HttpResponse(buf.getvalue(), content_type="image/png")
>>>>>>> Stashed changes
        img = qrcode.make(store_url, image_factory=qrcode.image.svg.SvgPathImage)
        buf = io.BytesIO()
        img.save(buf)
        return HttpResponse(buf.getvalue(), content_type="image/svg+xml")


class PublicStoreSettingsView(APIView):
    """Pharmacy owner management of public store settings."""

    permission_classes = (IsAuthenticated, HasPharmacyAccess)

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH"):
            return [IsPharmacyOwner()]
        return [HasPharmacyAccess()]

    def get(self, request):
        pharmacy = generics.get_object_or_404(Pharmacy, owner=request.user)
        settings_obj, _ = pharmacy.public_settings.get_or_create(pharmacy=pharmacy)
        serializer = PublicStoreSettingsSerializer(settings_obj)
        return success_response(data=serializer.data)

    def put(self, request):
        pharmacy = generics.get_object_or_404(Pharmacy, owner=request.user)
        settings_obj, _ = pharmacy.public_settings.get_or_create(pharmacy=pharmacy)
        serializer = PublicStoreSettingsSerializer(settings_obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Public store settings updated.")