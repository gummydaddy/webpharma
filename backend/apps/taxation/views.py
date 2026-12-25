from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from common.permissions import HasPharmacyAccess, IsPharmacyOwner, get_current_pharmacy
from common.responses import success_response

from .models import PharmacyTaxProfile, TaxCategory
from .serializers import (
    PharmacyTaxProfileSerializer,
    TaxCalculationRequestSerializer,
    TaxCategorySerializer,
)
from .services import calculate_tax


class TaxCategoryListView(generics.ListAPIView):
    queryset = TaxCategory.objects.filter(is_active=True).order_by("hsn_code")
    serializer_class = TaxCategorySerializer
    permission_classes = (AllowAny,)


class TaxCategoryByHSNView(generics.ListAPIView):
    serializer_class = TaxCategorySerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        return TaxCategory.objects.filter(hsn_code=self.kwargs["code"], is_active=True)


class PharmacyTaxProfileView(APIView):
    permission_classes = (HasPharmacyAccess,)

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        profile, _ = PharmacyTaxProfile.objects.get_or_create(
            pharmacy=pharmacy,
            defaults={"state_code": pharmacy.state_code},
        )
        return success_response(data=PharmacyTaxProfileSerializer(profile).data)

    def put(self, request):
        if not IsPharmacyOwner().has_permission(request, self):
            self.permission_denied(request)
        pharmacy = get_current_pharmacy(request.user)
        profile, _ = PharmacyTaxProfile.objects.get_or_create(
            pharmacy=pharmacy,
            defaults={"state_code": pharmacy.state_code},
        )
        serializer = PharmacyTaxProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Tax profile updated.")


class TaxCalculateView(APIView):
    """Calculates GST server-side using effective-dated central TaxCategory (never trusts client rate)."""

    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = TaxCalculationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = generics.get_object_or_404(
            TaxCategory,
            pk=serializer.validated_data["tax_category_id"],
            is_active=True,
        )
        result = calculate_tax(
            amount=serializer.validated_data["amount"],
            gst_rate=category.gst_rate,
            intra_state=serializer.validated_data["intra_state"],
            tax_inclusive=serializer.validated_data["tax_inclusive"],
        )
        result["hsn_code"] = category.hsn_code
        return success_response(data=result)
