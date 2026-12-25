from rest_framework import generics, status
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from common.permissions import (
    HasPharmacyAccess,
    HasStaffRole,
    IsPharmacyOwner,
    IsPlatformAdmin,
    PharmacyScopedQuerysetMixin,
    get_current_pharmacy,
)
from common.responses import success_response

from .models import Pharmacy, PharmacyOperatingHours, PharmacyStaff
from .serializers import (
    PharmacyLocationSerializer,
    PharmacyOperatingHoursSerializer,
    PharmacySerializer,
    PharmacyStaffSerializer,
)


def calculate_profile_completion(pharmacy: Pharmacy) -> dict:
    checks = {
        "pharmacy_name": bool(pharmacy.pharmacy_name),
        "description": bool(pharmacy.description),
        "contact_number": bool(pharmacy.contact_number),
        "address": bool(pharmacy.address_line_1 and pharmacy.city and pharmacy.district and pharmacy.pincode != "000000"),
        "coordinates": pharmacy.latitude is not None and pharmacy.longitude is not None,
        "operating_hours": pharmacy.operating_hours.exists(),
    }
    completed = sum(1 for v in checks.values() if v)
    percentage = round((completed / len(checks)) * 100)
    return {"percentage": percentage, "checks": checks}


class MyPharmacyView(generics.RetrieveUpdateAPIView):
    serializer_class = PharmacySerializer
    permission_classes = (HasPharmacyAccess,)

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH"):
            return [IsPharmacyOwner()]
        return [HasPharmacyAccess()]

    def get_object(self):
        return get_current_pharmacy(self.request.user)


class MyPharmacyCompletionView(APIView):
    permission_classes = (HasPharmacyAccess,)

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        return success_response(data=calculate_profile_completion(pharmacy))


class MyPharmacyLocationView(APIView):
    permission_classes = (IsPharmacyOwner,)

    def put(self, request):
        pharmacy = get_current_pharmacy(request.user)
        serializer = PharmacyLocationSerializer(pharmacy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_audit_event(
            action="pharmacy_location_updated",
            entity_type="Pharmacy",
            entity_id=pharmacy.id,
            actor=request.user,
            pharmacy=pharmacy,
            new_state=serializer.data,
            request=request,
        )
        return success_response(data=PharmacySerializer(pharmacy).data, message="Location updated.")


class MyPharmacyHoursView(APIView):
    permission_classes = (HasPharmacyAccess,)

    def get(self, request):
        pharmacy = get_current_pharmacy(request.user)
        hours = pharmacy.operating_hours.all()
        return success_response(data=PharmacyOperatingHoursSerializer(hours, many=True).data)

    def put(self, request):
        if not IsPharmacyOwner().has_permission(request, self):
            self.permission_denied(request)
        pharmacy = get_current_pharmacy(request.user)
        items = request.data if isinstance(request.data, list) else request.data.get("hours", [])
        serializer = PharmacyOperatingHoursSerializer(data=items, many=True)
        serializer.is_valid(raise_exception=True)
        pharmacy.operating_hours.all().delete()
        created = [
            PharmacyOperatingHours(pharmacy=pharmacy, **entry)
            for entry in serializer.validated_data
        ]
        PharmacyOperatingHours.objects.bulk_create(created)
        return success_response(
            data=PharmacyOperatingHoursSerializer(pharmacy.operating_hours.all(), many=True).data,
            message="Operating hours updated.",
        )


class PharmacyStaffListCreateView(PharmacyScopedQuerysetMixin, generics.ListCreateAPIView):
    queryset = PharmacyStaff.objects.select_related("user").all()
    serializer_class = PharmacyStaffSerializer
    permission_classes = (IsPharmacyOwner,)

    def perform_create(self, serializer):
        pharmacy = self.get_pharmacy()
        staff = serializer.save(pharmacy=pharmacy)
        log_audit_event(
            action="pharmacy_staff_added",
            entity_type="PharmacyStaff",
            entity_id=staff.id,
            actor=self.request.user,
            pharmacy=pharmacy,
            new_state={"user": str(staff.user_id), "role": staff.role},
            request=self.request,
        )


class AdminPharmacyListView(generics.ListAPIView):
    queryset = Pharmacy.objects.all().order_by("-created_at")
    serializer_class = PharmacySerializer
    permission_classes = (IsPlatformAdmin,)
    filterset_fields = ("verification_status", "state_code", "is_public")


class AdminPharmacySuspendView(APIView):
    permission_classes = (IsPlatformAdmin,)

    def post(self, request, pk):
        pharmacy = generics.get_object_or_404(Pharmacy, pk=pk)
        prev = pharmacy.verification_status
        pharmacy.verification_status = Pharmacy.Status.SUSPENDED
        pharmacy.is_public = False
        pharmacy.save(update_fields=["verification_status", "is_public"])
        log_audit_event(
            action="pharmacy_suspended",
            entity_type="Pharmacy",
            entity_id=pharmacy.id,
            actor=request.user,
            pharmacy=pharmacy,
            previous_state={"verification_status": prev},
            new_state={"verification_status": pharmacy.verification_status},
            request=request,
        )
        return success_response(data=PharmacySerializer(pharmacy).data, message="Pharmacy suspended.", http_status=status.HTTP_200_OK)
