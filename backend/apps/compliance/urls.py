from django.urls import path

from .views import (
    ComplianceRequirementListView,
    ComplianceStatusView,
    PharmacyDocumentDetailView,
    PharmacyDocumentListCreateView,
    RegisteredPharmacistListCreateView,
)

urlpatterns = [
    path("requirements/", ComplianceRequirementListView.as_view(), name="compliance-requirements"),
    path("documents/", PharmacyDocumentListCreateView.as_view(), name="compliance-documents"),
    path("documents/<uuid:pk>/", PharmacyDocumentDetailView.as_view(), name="compliance-document-detail"),
    path("status/", ComplianceStatusView.as_view(), name="compliance-status"),
    path("pharmacists/", RegisteredPharmacistListCreateView.as_view(), name="compliance-pharmacists"),
]
