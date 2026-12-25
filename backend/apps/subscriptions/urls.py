from django.urls import path

from .views import (
    CurrentSubscriptionView,
    SubscriptionCancelView,
    SubscriptionCheckoutView,
    SubscriptionPaymentListView,
    SubscriptionPlanListView,
)

urlpatterns = [
    path("plans/", SubscriptionPlanListView.as_view(), name="subscription-plans"),
    path("current/", CurrentSubscriptionView.as_view(), name="subscription-current"),
    path("checkout/", SubscriptionCheckoutView.as_view(), name="subscription-checkout"),
    path("cancel/", SubscriptionCancelView.as_view(), name="subscription-cancel"),
    path("payments/", SubscriptionPaymentListView.as_view(), name="subscription-payments"),
]
