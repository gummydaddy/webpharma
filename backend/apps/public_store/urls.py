from django.urls import path

from .views import (
    PublicStoreListView,
    PublicStoreMedicinesView,
    PublicStoreProfileView,
    PublicStoreQRCodeView,
    PublicStoreSettingsView,
)

urlpatterns = [
    path("", PublicStoreListView.as_view(), name="public-store-list"),
    path("settings/", PublicStoreSettingsView.as_view(), name="public-store-settings"),
    path("<slug:slug>/", PublicStoreProfileView.as_view(), name="public-store-profile"),
    path("<slug:slug>/medicines/", PublicStoreMedicinesView.as_view(), name="public-store-medicines"),
    path("<slug:slug>/qr/", PublicStoreQRCodeView.as_view(), name="public-store-qr"),
]