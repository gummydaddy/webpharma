from django.urls import path

from .views import PublicStoreMedicinesView, PublicStoreProfileView, PublicStoreQRCodeView

urlpatterns = [
    path("<slug:slug>/", PublicStoreProfileView.as_view(), name="public-store-profile"),
    path("<slug:slug>/medicines/", PublicStoreMedicinesView.as_view(), name="public-store-medicines"),
    path("<slug:slug>/qr/", PublicStoreQRCodeView.as_view(), name="public-store-qr"),
]
