from django.contrib import admin
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.audit.views import AdminAuditLogListView
from apps.compliance.views import (
    AdminComplianceQueueView,
    AdminRejectDocumentView,
    AdminVerifyDocumentView,
)
from apps.medicine_catalog.views import (
    CatalogueReviewApproveView,
    CatalogueReviewQueueView,
    CatalogueReviewRejectView,
    CatalogueSubmissionDetailView,
    CatalogueSubmissionListCreateView,
    ManufacturerListView,
)
from apps.pharmacies.views import AdminPharmacyListView, AdminPharmacySuspendView
from apps.subscriptions.views import AdminSubscriptionListView, PaymentWebhookView


def health_check(_request):
    return JsonResponse(
        {
            "success": True,
            "message": "Pharmacy platform API is running",
            "data": {"status": "ok"},
            "meta": {},
        }
    )


def redirect_to_frontend(request):
    return redirect("https://webpharmacy.socyfie.com")


api_v1_patterns = [
    path("health/", health_check, name="health-check"),
    path("auth/", include("apps.accounts.urls")),
    path("pharmacies/", include("apps.pharmacies.urls")),
    path("compliance/", include("apps.compliance.urls")),
    path("medicines/", include("apps.medicine_catalog.urls")),
    path("manufacturers/", ManufacturerListView.as_view(), name="manufacturer-list"),
    path("catalogue/submissions/", CatalogueSubmissionListCreateView.as_view(), name="catalogue-submissions"),
    path("catalogue/submissions/<uuid:pk>/", CatalogueSubmissionDetailView.as_view(), name="catalogue-submission-detail"),
    path("catalogue/review-queue/", CatalogueReviewQueueView.as_view(), name="catalogue-review-queue"),
    path("catalogue/review/<uuid:pk>/approve/", CatalogueReviewApproveView.as_view(), name="catalogue-review-approve"),
    path("catalogue/review/<uuid:pk>/reject/", CatalogueReviewRejectView.as_view(), name="catalogue-review-reject"),
    path("inventory/", include("apps.inventory.urls")),
    path("taxation/", include("apps.taxation.urls")),
    path("subscriptions/", include("apps.subscriptions.urls")),
    path("webhooks/payment-provider/", PaymentWebhookView.as_view(), name="payment-webhook"),
    path("public/stores/", include("apps.public_store.urls")),
    # Admin API namespace
    path("admin/pharmacies/", AdminPharmacyListView.as_view(), name="admin-pharmacies"),
    path("admin/pharmacies/<uuid:pk>/suspend/", AdminPharmacySuspendView.as_view(), name="admin-pharmacy-suspend"),
    path("admin/compliance/queue/", AdminComplianceQueueView.as_view(), name="admin-compliance-queue"),
    path("admin/compliance/<uuid:pk>/verify/", AdminVerifyDocumentView.as_view(), name="admin-compliance-verify"),
    path("admin/compliance/<uuid:pk>/reject/", AdminRejectDocumentView.as_view(), name="admin-compliance-reject"),
    path("admin/subscriptions/", AdminSubscriptionListView.as_view(), name="admin-subscriptions"),
    path("admin/audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
]

urlpatterns = [
    path("", redirect_to_frontend, name="redirect-to-frontend"),
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
