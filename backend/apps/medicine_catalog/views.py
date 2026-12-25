from django.db.models import Q
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.manufacturers.models import Manufacturer
from common.permissions import HasPharmacyAccess, IsPlatformAdmin, PharmacyScopedQuerysetMixin, get_current_pharmacy
from common.responses import error_response, success_response

from .models import CatalogueSubmission, Medicine, MedicineCategory, MedicineVariant
from .serializers import (
    CatalogueSubmissionSerializer,
    ManufacturerSerializer,
    MedicineCategorySerializer,
    MedicineSerializer,
    MedicineVariantSerializer,
)
from .services import approve_submission, reject_submission
from .tasks import process_catalogue_submission


class MedicineListView(generics.ListAPIView):
    """Read-only shared catalogue browse endpoint (no PATCH exposed to pharmacies)."""

    queryset = Medicine.objects.filter(is_active=True).select_related("manufacturer", "category").prefetch_related("variants").order_by("generic_name", "brand_name")
    serializer_class = MedicineSerializer
    permission_classes = (AllowAny,)
    filterset_fields = ("category", "manufacturer", "dosage_form", "catalogue_status")
    ordering_fields = ("brand_name", "generic_name", "created_at")


class MedicineSearchView(generics.ListAPIView):
    """Search medicines by brand, generic name, dosage form, strength, or barcode."""

    serializer_class = MedicineSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        q = self.request.query_params.get("q", "").strip()
        qs = Medicine.objects.filter(is_active=True).select_related("manufacturer", "category").prefetch_related("variants")
        if not q:
            return qs
        terms = [t for t in q.split() if t]
        for term in terms:
            qs = qs.filter(
                Q(brand_name__icontains=term)
                | Q(generic_name__icontains=term)
                | Q(dosage_form__icontains=term)
                | Q(variants__strength__icontains=term)
                | Q(variants__variant_name__icontains=term)
                | Q(variants__barcode=term)
            )
        return qs.distinct().order_by("generic_name", "brand_name")


class MedicineDetailView(generics.RetrieveAPIView):
    queryset = Medicine.objects.filter(is_active=True).select_related("manufacturer", "category").prefetch_related("variants").order_by("generic_name", "brand_name")
    serializer_class = MedicineSerializer
    permission_classes = (AllowAny,)


class MedicineVariantsView(generics.ListAPIView):
    serializer_class = MedicineVariantSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        return MedicineVariant.objects.filter(medicine_id=self.kwargs["pk"], is_active=True)


class MedicineCategoryListView(generics.ListAPIView):
    queryset = MedicineCategory.objects.filter(is_active=True)
    serializer_class = MedicineCategorySerializer
    permission_classes = (AllowAny,)


class ManufacturerListView(generics.ListAPIView):
    queryset = Manufacturer.objects.filter(is_active=True)
    serializer_class = ManufacturerSerializer
    permission_classes = (AllowAny,)


class BarcodeLookupView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request, code: str):
        variant = (
            MedicineVariant.objects.filter(Q(barcode=code) | Q(barcodes__code=code), is_active=True)
            .select_related("medicine")
            .first()
        )
        if not variant:
            return error_response("No medicine variant found for this barcode.", http_status=404)
        return success_response(data=MedicineVariantSerializer(variant).data)


class CatalogueSubmissionListCreateView(PharmacyScopedQuerysetMixin, generics.ListCreateAPIView):
    queryset = CatalogueSubmission.objects.all().order_by("-created_at")
    serializer_class = CatalogueSubmissionSerializer
    permission_classes = (IsAuthenticated, HasPharmacyAccess)

    def perform_create(self, serializer):
        pharmacy = get_current_pharmacy(self.request.user)
        submission = serializer.save(
            submitted_by=self.request.user,
            pharmacy=pharmacy,
            status=CatalogueSubmission.Status.RECEIVED,
        )
        process_catalogue_submission.delay(str(submission.id))


class CatalogueSubmissionDetailView(PharmacyScopedQuerysetMixin, generics.RetrieveAPIView):
    queryset = CatalogueSubmission.objects.all()
    serializer_class = CatalogueSubmissionSerializer
    permission_classes = (IsAuthenticated, HasPharmacyAccess)


class CatalogueReviewQueueView(generics.ListAPIView):
    queryset = CatalogueSubmission.objects.filter(
        status__in=(
            CatalogueSubmission.Status.PENDING_REVIEW,
            CatalogueSubmission.Status.DUPLICATE_CHECK,
        )
    ).order_by("created_at")
    serializer_class = CatalogueSubmissionSerializer
    permission_classes = (IsPlatformAdmin,)


class CatalogueReviewApproveView(APIView):
    permission_classes = (IsPlatformAdmin,)

    def post(self, request, pk):
        submission = generics.get_object_or_404(CatalogueSubmission, pk=pk)
        submission, medicine = approve_submission(
            submission=submission,
            reviewer=request.user,
            notes=request.data.get("notes", ""),
            link_medicine_id=request.data.get("link_medicine_id"),
            request=request,
        )
        return success_response(
            data={
                "submission": CatalogueSubmissionSerializer(submission).data,
                "medicine": MedicineSerializer(medicine).data,
            },
            message="Submission approved.",
        )


class CatalogueReviewRejectView(APIView):
    permission_classes = (IsPlatformAdmin,)

    def post(self, request, pk):
        submission = generics.get_object_or_404(CatalogueSubmission, pk=pk)
        submission = reject_submission(
            submission=submission,
            reviewer=request.user,
            notes=request.data.get("notes", ""),
            request=request,
        )
        return success_response(
            data=CatalogueSubmissionSerializer(submission).data,
            message="Submission rejected.",
        )
