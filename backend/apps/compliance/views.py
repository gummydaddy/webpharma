from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from common.permissions import (
    HasStaffRole,
    IsPlatformAdmin,
    PharmacyScopedQuerysetMixin,
    get_current_pharmacy,
)
from common.responses import error_response, success_response

from .models import ComplianceRequirement, PharmacyDocument, RegisteredPharmacist
from .serializers import (
    AdminDocumentDecisionSerializer,
    ComplianceRequirementSerializer,
    PharmacyDocumentSerializer,
    RegisteredPharmacistSerializer,
)


class ComplianceRequirementListView(generics.ListAPIView):
    """Returns active central + state-specific compliance requirements for the user's pharmacy."""

    serializer_class = ComplianceRequirementSerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist",)

    def get_queryset(self):
        pharmacy = get_current_pharmacy(self.request.user)
        state_code = self.request.query_params.get("state_code", pharmacy.state_code if pharmacy else "")
        business_type = self.request.query_params.get("business_type", pharmacy.business_type if pharmacy else "")
        today = timezone.localdate()
        return ComplianceRequirement.objects.filter(
            is_active=True,
            effective_from__lte=today,
        ).filter(
            Q(effective_until__isnull=True) | Q(effective_until__gte=today)
        ).filter(
            Q(state_code="") | Q(state_code=state_code)
        ).filter(
            Q(business_type="") | Q(business_type=business_type)
        )


class PharmacyDocumentListCreateView(PharmacyScopedQuerysetMixin, generics.ListCreateAPIView):
    """Never gated by HasActiveSubscription so pharmacies always retain access to legal docs."""

    queryset = PharmacyDocument.objects.all().order_by("-created_at")
    serializer_class = PharmacyDocumentSerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist",)

    def perform_create(self, serializer):
        pharmacy = self.get_pharmacy()
        doc = serializer.save(pharmacy=pharmacy, verification_status=PharmacyDocument.Status.PENDING)
        log_audit_event(
            action="compliance_document_uploaded",
            entity_type="PharmacyDocument",
            entity_id=doc.id,
            actor=self.request.user,
            pharmacy=pharmacy,
            new_state={"document_type": doc.document_type, "verification_status": doc.verification_status},
            request=self.request,
        )


class PharmacyDocumentDetailView(PharmacyScopedQuerysetMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = PharmacyDocument.objects.all()
    serializer_class = PharmacyDocumentSerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist",)


class RegisteredPharmacistListCreateView(PharmacyScopedQuerysetMixin, generics.ListCreateAPIView):
    queryset = RegisteredPharmacist.objects.all().order_by("-created_at")
    serializer_class = RegisteredPharmacistSerializer
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist",)

    def perform_create(self, serializer):
        serializer.save(pharmacy=self.get_pharmacy())


class ComplianceStatusView(APIView):
    permission_classes = (HasStaffRole,)
    allowed_pharmacy_roles = ("pharmacist",)

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        docs = pharmacy.documents.all()
        summary = {
            "pharmacy_verification_status": pharmacy.verification_status,
            "total_documents": docs.count(),
            "verified": docs.filter(verification_status=PharmacyDocument.Status.VERIFIED).count(),
            "pending": docs.filter(verification_status=PharmacyDocument.Status.PENDING).count(),
            "rejected": docs.filter(verification_status=PharmacyDocument.Status.REJECTED).count(),
            "expired": docs.filter(verification_status=PharmacyDocument.Status.EXPIRED).count(),
        }
        return success_response(data=summary)


class AdminComplianceQueueView(generics.ListAPIView):
    queryset = PharmacyDocument.objects.filter(
        verification_status__in=(PharmacyDocument.Status.PENDING, PharmacyDocument.Status.UNDER_REVIEW)
    ).select_related("pharmacy").order_by("created_at")
    serializer_class = PharmacyDocumentSerializer
    permission_classes = (IsPlatformAdmin,)


class AdminVerifyDocumentView(APIView):
    permission_classes = (IsPlatformAdmin,)

    def post(self, request, pk):
        doc = generics.get_object_or_404(PharmacyDocument, pk=pk)
        prev = doc.verification_status
        doc.verification_status = PharmacyDocument.Status.VERIFIED
        doc.rejection_reason = ""
        doc.verified_by = request.user
        doc.verified_at = timezone.now()
        doc.save(update_fields=["verification_status", "rejection_reason", "verified_by", "verified_at"])
        log_audit_event(
            action="compliance_document_verified",
            entity_type="PharmacyDocument",
            entity_id=doc.id,
            actor=request.user,
            pharmacy=doc.pharmacy,
            previous_state={"verification_status": prev},
            new_state={"verification_status": doc.verification_status},
            request=request,
        )
        return success_response(data=PharmacyDocumentSerializer(doc).data, message="Document verified.")


class AdminRejectDocumentView(APIView):
    permission_classes = (IsPlatformAdmin,)

    def post(self, request, pk):
        doc = generics.get_object_or_404(PharmacyDocument, pk=pk)
        serializer = AdminDocumentDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get("rejection_reason", "").strip()
        if not reason:
            return error_response("Rejection reason is required.", http_status=status.HTTP_400_BAD_REQUEST)
        prev = doc.verification_status
        doc.verification_status = PharmacyDocument.Status.REJECTED
        doc.rejection_reason = reason
        doc.verified_by = request.user
        doc.verified_at = timezone.now()
        doc.save(update_fields=["verification_status", "rejection_reason", "verified_by", "verified_at"])
        log_audit_event(
            action="compliance_document_rejected",
            entity_type="PharmacyDocument",
            entity_id=doc.id,
            actor=request.user,
            pharmacy=doc.pharmacy,
            previous_state={"verification_status": prev},
            new_state={"verification_status": doc.verification_status, "rejection_reason": reason},
            request=request,
        )
        return success_response(data=PharmacyDocumentSerializer(doc).data, message="Document rejected.")
