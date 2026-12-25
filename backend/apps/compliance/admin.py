from django.contrib import admin

from .models import ComplianceRequirement, PharmacyDocument, PharmacyDocumentVersion, RegisteredPharmacist

admin.site.register(PharmacyDocument)
admin.site.register(PharmacyDocumentVersion)
admin.site.register(RegisteredPharmacist)
admin.site.register(ComplianceRequirement)
