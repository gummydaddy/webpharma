from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission


def get_current_pharmacy_and_role(user):
    """Returns (pharmacy, role) for an authenticated owner or active staff member.

    Never trusts client-supplied pharmacy_id.
    """
    if not user or not user.is_authenticated:
        return None, None

    pharmacy = getattr(user, "pharmacy", None)
    if pharmacy is not None and not pharmacy.is_deleted:
        return pharmacy, "owner"

    staff = getattr(user, "staff_membership", None)
    if staff is not None and staff.is_active and not staff.pharmacy.is_deleted:
        return staff.pharmacy, staff.role

    return None, None


def get_current_pharmacy(user):
    pharmacy, _ = get_current_pharmacy_and_role(user)
    return pharmacy


class IsPlatformAdmin(BasePermission):
    """Grants access only to authenticated platform administrators."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "is_platform_admin", False))


class HasPharmacyAccess(BasePermission):
    """Requires the user to own a pharmacy or be an active staff member."""

    def has_permission(self, request, view) -> bool:
        return get_current_pharmacy(request.user) is not None


class IsPharmacyOwner(BasePermission):
    """Requires the user to be the owner of their pharmacy."""

    def has_permission(self, request, view) -> bool:
        pharmacy, role = get_current_pharmacy_and_role(request.user)
        return pharmacy is not None and role == "owner"


class HasStaffRole(BasePermission):
    """Enforces allowed roles defined via view.allowed_pharmacy_roles (defaults to owner only)."""

    def has_permission(self, request, view) -> bool:
        pharmacy, role = get_current_pharmacy_and_role(request.user)
        if not pharmacy:
            return False
        if role == "owner":
            return True
        allowed = getattr(view, "allowed_pharmacy_roles", ())
        return role in allowed


class HasActiveSubscription(BasePermission):
    """Enforces active/trial/grace-period subscription server-side.

    Never attach this permission to legal document or data export endpoints.
    """

    def has_permission(self, request, view) -> bool:
        from apps.subscriptions.services import has_active_entitlement

        pharmacy = get_current_pharmacy(request.user)
        if not pharmacy:
            return False
        return has_active_entitlement(pharmacy)


class PharmacyScopedQuerysetMixin:
    """Strictly scopes DRF querysets to the authenticated user's pharmacy."""

    pharmacy_filter_field = "pharmacy"

    def get_pharmacy(self):
        pharmacy = get_current_pharmacy(self.request.user)
        if pharmacy is None:
            raise PermissionDenied("No active pharmacy associated with this account.")
        return pharmacy

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(**{self.pharmacy_filter_field: self.get_pharmacy()})
