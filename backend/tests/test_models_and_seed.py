from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.compliance.models import ComplianceRequirement
from apps.inventory.models import InventoryBatch, PharmacyInventory, StockMovement
from apps.locations.models import IndianState
from apps.medicine_catalog.models import Medicine, MedicineVariant
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import SubscriptionPlan
from apps.taxation.models import TaxCategory


@pytest.mark.django_db
def test_seed_initial_data_is_idempotent():
    call_command("seed_initial_data")
    first_counts = (
        IndianState.objects.count(),
        ComplianceRequirement.objects.count(),
        TaxCategory.objects.count(),
        SubscriptionPlan.objects.count(),
        Medicine.objects.count(),
        MedicineVariant.objects.count(),
    )
    call_command("seed_initial_data")
    second_counts = (
        IndianState.objects.count(),
        ComplianceRequirement.objects.count(),
        TaxCategory.objects.count(),
        SubscriptionPlan.objects.count(),
        Medicine.objects.count(),
        MedicineVariant.objects.count(),
    )
    assert first_counts == second_counts
    assert first_counts[0] == 36
    assert first_counts[3] == 3
    assert first_counts[5] == 1


@pytest.mark.django_db
def test_two_pharmacies_share_variant_with_independent_inventory_and_batches():
    call_command("seed_initial_data")
    variant = MedicineVariant.objects.get()
    tax = TaxCategory.objects.get(hsn_code="3004")

    owner_a = User.objects.create_user(
        username="owner_a",
        email="a@example.com",
        phone="9876543210",
        password="StrongPassword123!",
    )
    owner_b = User.objects.create_user(
        username="owner_b",
        email="b@example.com",
        phone="9876543211",
        password="StrongPassword123!",
    )

    pharmacy_a = Pharmacy.objects.create(
        owner=owner_a,
        pharmacy_name="City Medical A",
        slug="city-medical-a",
        contact_number="9876543210",
        address_line_1="Main Market",
        city="Lucknow",
        district="Lucknow",
        state_code="09",
        pincode="226001",
    )
    pharmacy_b = Pharmacy.objects.create(
        owner=owner_b,
        pharmacy_name="City Medical B",
        slug="city-medical-b",
        contact_number="9876543211",
        address_line_1="Station Road",
        city="Lucknow",
        district="Lucknow",
        state_code="09",
        pincode="226002",
    )

    inv_a = PharmacyInventory.objects.create(
        pharmacy=pharmacy_a,
        medicine_variant=variant,
        mrp=Decimal("55.00"),
        selling_price=Decimal("45.00"),
        purchase_price=Decimal("32.00"),
        tax_category=tax,
    )
    inv_b = PharmacyInventory.objects.create(
        pharmacy=pharmacy_b,
        medicine_variant=variant,
        mrp=Decimal("55.00"),
        selling_price=Decimal("48.00"),
        purchase_price=Decimal("33.50"),
        tax_category=tax,
    )

    batch_a = InventoryBatch.objects.create(
        inventory=inv_a,
        batch_number="A-001",
        expiry_date=date.today() + timedelta(days=365),
        quantity_received=20,
        quantity_available=20,
    )
    batch_b = InventoryBatch.objects.create(
        inventory=inv_b,
        batch_number="B-001",
        expiry_date=date.today() + timedelta(days=365),
        quantity_received=12,
        quantity_available=12,
    )

    StockMovement.objects.create(
        batch=batch_a,
        movement_type=StockMovement.MovementType.PURCHASE,
        quantity_change=20,
        performed_by=owner_a,
    )

    assert MedicineVariant.objects.count() == 1
    assert inv_a.medicine_variant_id == inv_b.medicine_variant_id
    assert inv_a.selling_price == Decimal("45.00")
    assert inv_b.selling_price == Decimal("48.00")
    assert batch_a.quantity_available == 20
    assert batch_b.quantity_available == 12


@pytest.mark.django_db
def test_inventory_and_batch_constraints():
    call_command("seed_initial_data")
    variant = MedicineVariant.objects.get()
    tax = TaxCategory.objects.get(hsn_code="3004")
    owner = User.objects.create_user(
        username="owner_c",
        email="c@example.com",
        phone="9876543212",
        password="StrongPassword123!",
    )
    pharmacy = Pharmacy.objects.create(
        owner=owner,
        pharmacy_name="Care Pharmacy",
        slug="care-pharmacy",
        contact_number="9876543212",
        address_line_1="Civil Lines",
        city="Jaipur",
        district="Jaipur",
        state_code="08",
        pincode="302001",
    )
    inv = PharmacyInventory.objects.create(
        pharmacy=pharmacy,
        medicine_variant=variant,
        mrp=Decimal("50.00"),
        selling_price=Decimal("45.00"),
        tax_category=tax,
    )

    # Duplicate listing for same pharmacy + variant must fail
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            PharmacyInventory.objects.create(
                pharmacy=pharmacy,
                medicine_variant=variant,
                mrp=Decimal("50.00"),
                selling_price=Decimal("40.00"),
                tax_category=tax,
            )

    # Negative selling price must fail
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            inv.selling_price = Decimal("-1.00")
            inv.save(update_fields=["selling_price"])

    # Available quantity exceeding received quantity must fail
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            InventoryBatch.objects.create(
                inventory=inv,
                batch_number="BAD-01",
                expiry_date=date.today() + timedelta(days=180),
                quantity_received=10,
                quantity_available=11,
            )


@pytest.mark.django_db
def test_soft_delete_hides_record_from_default_manager():
    owner = User.objects.create_user(
        username="owner_d",
        email="d@example.com",
        phone="9876543213",
        password="StrongPassword123!",
    )
    pharmacy = Pharmacy.objects.create(
        owner=owner,
        pharmacy_name="SoftDelete Pharmacy",
        slug="softdelete-pharmacy",
        contact_number="9876543213",
        address_line_1="MG Road",
        city="Pune",
        district="Pune",
        state_code="27",
        pincode="411001",
    )
    pharmacy.delete()
    assert Pharmacy.objects.filter(pk=pharmacy.pk).count() == 0
    assert Pharmacy.all_objects.filter(pk=pharmacy.pk).count() == 1
    pharmacy.restore()
    assert Pharmacy.objects.filter(pk=pharmacy.pk).count() == 1
