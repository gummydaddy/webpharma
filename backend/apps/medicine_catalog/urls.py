from django.urls import path

from .views import (
    BarcodeLookupView,
    MedicineCategoryListView,
    MedicineDetailView,
    MedicineListView,
    MedicineSearchView,
    MedicineVariantsView,
)

urlpatterns = [
    path("", MedicineListView.as_view(), name="medicine-list"),
    path("search/", MedicineSearchView.as_view(), name="medicine-search"),
    path("categories/", MedicineCategoryListView.as_view(), name="medicine-categories"),
    path("barcode/<str:code>/", BarcodeLookupView.as_view(), name="medicine-barcode"),
    path("<uuid:pk>/", MedicineDetailView.as_view(), name="medicine-detail"),
    path("<uuid:pk>/variants/", MedicineVariantsView.as_view(), name="medicine-variants"),
]
