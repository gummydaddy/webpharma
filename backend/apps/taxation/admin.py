from django.contrib import admin

from .models import PharmacyTaxProfile, TaxCategory, TaxRateRevision

admin.site.register(TaxCategory)
admin.site.register(TaxRateRevision)
admin.site.register(PharmacyTaxProfile)
