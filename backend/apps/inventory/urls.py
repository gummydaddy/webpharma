from django.urls import path

from .views import (
    ExpiringBatchListView,
    InventoryBatchAdjustView,
    InventoryBatchListCreateView,
    InventoryDetailView,
    InventoryExportCSVView,
    InventoryListCreateView,
    InventoryPriceUpdateView,
    LowStockListView,
    StockMovementListView,
)

urlpatterns = [
    path("", InventoryListCreateView.as_view(), name="inventory-list-create"),
    path("movements/", StockMovementListView.as_view(), name="inventory-movements"),
    path("low-stock/", LowStockListView.as_view(), name="inventory-low-stock"),
    path("expiring/", ExpiringBatchListView.as_view(), name="inventory-expiring"),
    path("export/", InventoryExportCSVView.as_view(), name="inventory-export"),
    path("<uuid:pk>/", InventoryDetailView.as_view(), name="inventory-detail"),
    path("<uuid:pk>/price/", InventoryPriceUpdateView.as_view(), name="inventory-price"),
    path("<uuid:pk>/batches/", InventoryBatchListCreateView.as_view(), name="inventory-batches"),
    path("batches/<uuid:pk>/adjust/", InventoryBatchAdjustView.as_view(), name="inventory-batch-adjust"),
]
