"""Idempotent seed command for initial reference and pilot catalogue data."""

from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.compliance.models import ComplianceRequirement, DocumentType
from apps.locations.models import IndianState
from apps.manufacturers.models import Manufacturer
from apps.medicine_catalog.models import (
    ActiveIngredient,
    CatalogueSource,
    Medicine,
    MedicineCategory,
    MedicineIngredient,
    MedicineRevision,
    MedicineVariant,
)
from apps.subscriptions.models import SubscriptionPlan
from apps.taxation.models import TaxCategory

INDIAN_STATES = [
    ("01", "Jammu and Kashmir", True),
    ("02", "Himachal Pradesh", False),
    ("03", "Punjab", False),
    ("04", "Chandigarh", True),
    ("05", "Uttarakhand", False),
    ("06", "Haryana", False),
    ("07", "Delhi", True),
    ("08", "Rajasthan", False),
    ("09", "Uttar Pradesh", False),
    ("10", "Bihar", False),
    ("11", "Sikkim", False),
    ("12", "Arunachal Pradesh", False),
    ("13", "Nagaland", False),
    ("14", "Manipur", False),
    ("15", "Mizoram", False),
    ("16", "Tripura", False),
    ("17", "Meghalaya", False),
    ("18", "Assam", False),
    ("19", "West Bengal", False),
    ("20", "Jharkhand", False),
    ("21", "Odisha", False),
    ("22", "Chhattisgarh", False),
    ("23", "Madhya Pradesh", False),
    ("24", "Gujarat", False),
    ("26", "Dadra and Nagar Haveli and Daman and Diu", True),
    ("27", "Maharashtra", False),
    ("29", "Karnataka", False),
    ("30", "Goa", False),
    ("31", "Lakshadweep", True),
    ("32", "Kerala", False),
    ("33", "Tamil Nadu", False),
    ("34", "Puducherry", True),
    ("35", "Andaman and Nicobar Islands", True),
    ("36", "Telangana", False),
    ("37", "Andhra Pradesh", False),
    ("38", "Ladakh", True),
]

COMPLIANCE_TEMPLATES = [
    (DocumentType.RETAIL_DRUG_LICENSE, "retail", True, True, "Pre-counsel template: Form 20/21."),
    (DocumentType.WHOLESALE_DRUG_LICENSE, "wholesale", True, True, "Pre-counsel template: Form 20B/21B."),
    (DocumentType.GST_CERTIFICATE, "", True, False, "GST registration certificate if applicable."),
    (DocumentType.PAN, "", True, False, "Business or proprietor PAN."),
    (DocumentType.PHARMACIST_REGISTRATION, "retail", True, True, "State Pharmacy Council registration."),
    (DocumentType.SHOP_ESTABLISHMENT, "", False, True, "Shop & Establishment certificate where applicable."),
    (DocumentType.IDENTITY_PROOF, "", True, False, "Authorized signatory identity proof."),
]

TAX_CATEGORIES = [
    ("3004", "Medicaments consisting of mixed or unmixed products (general)", Decimal("12.00")),
    ("3003", "Medicaments not put up in measured doses", Decimal("12.00")),
    ("300490", "Life-saving / concessional drugs (verify HSN schedule with CA)", Decimal("5.00")),
    ("3002", "Vaccines & immunological products (verify schedule with CA)", Decimal("5.00")),
]

SUBSCRIPTION_PLANS = [
    {
        "slug": "starter",
        "name": "Starter",
        "description": "Digital profile, compliance vault, and core inventory for small pharmacies.",
        "monthly_price": Decimal("499.00"),
        "annual_price": Decimal("4990.00"),
        "max_medicines": 100,
        "max_staff": 1,
        "features": {"public_store": True, "batch_tracking": True, "excel_import": False},
    },
    {
        "slug": "professional",
        "name": "Professional",
        "description": "Expanded catalogue capacity, bulk Excel import, and team roles.",
        "monthly_price": Decimal("1499.00"),
        "annual_price": Decimal("14990.00"),
        "max_medicines": 2000,
        "max_staff": 5,
        "features": {"public_store": True, "batch_tracking": True, "excel_import": True},
    },
    {
        "slug": "business",
        "name": "Business",
        "description": "High-volume inventory, priority support, and advanced reporting.",
        "monthly_price": Decimal("2999.00"),
        "annual_price": Decimal("29990.00"),
        "max_medicines": 10000,
        "max_staff": 15,
        "features": {"public_store": True, "batch_tracking": True, "excel_import": True, "analytics": True},
    },
]


class Command(BaseCommand):
    help = "Seeds Indian states, baseline compliance templates, tax categories, subscription plans, and pilot medicine data."

    @transaction.atomic
    def handle(self, *args, **options):
        for code, name, is_ut in INDIAN_STATES:
            IndianState.objects.update_or_create(
                code=code,
                defaults={"name": name, "is_union_territory": is_ut, "is_active": True},
            )

        effective = date(2026, 1, 1)
        for doc_type, business_type, mandatory, requires_expiry, notes in COMPLIANCE_TEMPLATES:
            ComplianceRequirement.objects.update_or_create(
                jurisdiction_level=ComplianceRequirement.JurisdictionLevel.CENTRAL,
                state_code="",
                business_type=business_type,
                document_type=doc_type,
                effective_from=effective,
                defaults={
                    "is_mandatory": mandatory,
                    "requires_expiry": requires_expiry,
                    "public_visibility": False,
                    "notes": notes,
                    "is_active": True,
                },
            )

        for hsn_code, description, gst_rate in TAX_CATEGORIES:
            TaxCategory.objects.update_or_create(
                hsn_code=hsn_code,
                effective_from=effective,
                defaults={
                    "description": description,
                    "gst_rate": gst_rate,
                    "is_active": True,
                },
            )

        for plan in SUBSCRIPTION_PLANS:
            SubscriptionPlan.objects.update_or_create(
                slug=plan["slug"],
                defaults={**plan, "is_active": True},
            )

        source, _ = CatalogueSource.objects.update_or_create(
            name="WebPharma Seed Catalogue",
            defaults={
                "source_type": CatalogueSource.SourceType.MANUAL_SEED,
                "license_reference": "Internal placeholder data for development and pilot testing.",
                "redistribution_permitted": True,
                "is_active": True,
            },
        )

        analgesics, _ = MedicineCategory.objects.update_or_create(
            slug="analgesics-antipyretics",
            defaults={"name": "Analgesics & Antipyretics", "is_active": True},
        )
        MedicineCategory.objects.update_or_create(
            slug="antibiotics",
            defaults={"name": "Antibiotics", "is_active": True},
        )
        MedicineCategory.objects.update_or_create(
            slug="gastrointestinal",
            defaults={"name": "Gastrointestinal", "is_active": True},
        )

        manufacturer, _ = Manufacturer.objects.update_or_create(
            normalized_name="example pharma laboratories",
            defaults={"name": "Example Pharma Laboratories", "country": "India", "is_active": True},
        )

        paracetamol, _ = ActiveIngredient.objects.update_or_create(
            normalized_name="paracetamol",
            defaults={"name": "Paracetamol"},
        )

        medicine, created = Medicine.objects.get_or_create(
            normalized_brand_name="paracip example",
            dosage_form="Tablet",
            defaults={
                "brand_name": "Paracip Example",
                "generic_name": "Paracetamol",
                "normalized_generic_name": "paracetamol",
                "description": "Sample master medicine record for pilot acceptance testing.",
                "manufacturer": manufacturer,
                "composition": [{"ingredient": "Paracetamol", "strength": "500", "unit": "mg"}],
                "category": analgesics,
                "prescription_classification": "OTC",
                "catalogue_status": Medicine.CatalogueStatus.VERIFIED,
                "source": source,
                "is_active": True,
            },
        )

        MedicineIngredient.objects.get_or_create(
            medicine=medicine,
            ingredient=paracetamol,
            strength_value=Decimal("500.0000"),
            strength_unit="mg",
            basis="",
        )

        MedicineVariant.objects.get_or_create(
            medicine=medicine,
            variant_name="Paracetamol 500 mg Tablet (Strip of 10)",
            defaults={
                "strength": "500 mg",
                "dosage_form": "Tablet",
                "route": "Oral",
                "pack_size": Decimal("10.000"),
                "pack_unit": "tablet",
                "hsn_code": "3004",
                "is_active": True,
            },
        )

        if created:
            MedicineRevision.objects.create(
                medicine=medicine,
                version=1,
                data_snapshot={
                    "brand_name": medicine.brand_name,
                    "generic_name": medicine.generic_name,
                    "dosage_form": medicine.dosage_form,
                    "composition": medicine.composition,
                    "catalogue_status": medicine.catalogue_status,
                },
                change_reason="Initial seed record",
            )

        self.stdout.write(self.style.SUCCESS("Successfully seeded initial reference and pilot catalogue data."))
