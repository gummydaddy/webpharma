from django.contrib import admin

from .models import Pharmacy, PharmacyHoliday, PharmacyOperatingHours, PharmacyStaff, PublicStoreSettings


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = ("pharmacy_name", "slug", "state_code", "city", "verification_status", "is_public", "created_at")
    list_filter = ("verification_status", "is_public", "business_type", "state_code")
    search_fields = ("pharmacy_name", "slug", "city", "pincode", "contact_number")
    prepopulated_fields = {"slug": ("pharmacy_name",)}


admin.site.register(PharmacyOperatingHours)
admin.site.register(PharmacyHoliday)
admin.site.register(PharmacyStaff)
admin.site.register(PublicStoreSettings)
