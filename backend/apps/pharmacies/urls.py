from django.urls import path

from .views import (
    MyPharmacyCompletionView,
    MyPharmacyHoursView,
    MyPharmacyLocationView,
    MyPharmacyView,
    PharmacyStaffListCreateView,
)

urlpatterns = [
    path("me/", MyPharmacyView.as_view(), name="pharmacy-me"),
    path("me/completion/", MyPharmacyCompletionView.as_view(), name="pharmacy-completion"),
    path("me/location/", MyPharmacyLocationView.as_view(), name="pharmacy-location"),
    path("me/hours/", MyPharmacyHoursView.as_view(), name="pharmacy-hours"),
    path("me/staff/", PharmacyStaffListCreateView.as_view(), name="pharmacy-staff"),
]
