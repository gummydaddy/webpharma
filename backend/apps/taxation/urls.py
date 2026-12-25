from django.urls import path

from .views import (
    PharmacyTaxProfileView,
    TaxCalculateView,
    TaxCategoryByHSNView,
    TaxCategoryListView,
)

urlpatterns = [
    path("categories/", TaxCategoryListView.as_view(), name="tax-categories"),
    path("hsn/<str:code>/", TaxCategoryByHSNView.as_view(), name="tax-hsn"),
    path("profile/", PharmacyTaxProfileView.as_view(), name="tax-profile"),
    path("calculate/", TaxCalculateView.as_view(), name="tax-calculate"),
]
