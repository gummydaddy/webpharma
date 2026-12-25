from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.compliance.models import PharmacyDocument
from apps.compliance.tasks import check_expiring_documents
from apps.inventory.models import InventoryBatch, PharmacyInventory
from apps.inventory.tasks import check_low_stock_and_expiry
from apps.medicine_catalog.matching import find_duplicate_candidates
from apps.medicine_catalog.models import CatalogueReview, Medicine, MedicineRevision, MedicineVariant
from apps.medicine_catalog.normalization import (
    normalize_dosage_form,
    normalize_manufacturer_name,
    normalize_submission_payload,
    parse_strength,
)
from apps.notifications.models import Notification
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import PharmacySubscription, SubscriptionPlan
from apps.subscriptions.tasks import reconcile_subscription_statuses
from apps.taxation.models import TaxCategory


def test_normalization_helpers():
    assert normalize_dosage_form("TAB") == "Tablet"
    assert normalize_dosage_form("tabs") == "Tablet"
    assert normalize_dosage_form("cap") == "Capsule"
    assert parse_strength("500mg")["canonical"] == "500 mg"
    assert parse_strength("0.5 g")["canonical"] == "500 mg"
    assert normalize_manufacturer_name("Example Pharma Laboratories Pvt. Ltd.") == "example"


@pytest.mark.django_db
def test_duplicate_detection_and_branded_product_guard():
    call_command("seed_initial_data")

    # Generic-only duplicate matches seeded Paracetamol 500 mg Tablet
    dup_norm = normalize_submission_payload(
        {"generic_name": "PARACETAMOL 500 MG TAB", "dosage_form": "tab"}
    )
    matches = find_duplicate_candidates(dup_norm)
    assert len(matches) >= 1
    assert matches[0]["match_type"] in ("exact_structured", "high_similarity")

    # Distinct branded product sharing the same active ingredient must NOT match as exact duplicate
    other_brand = normalize_submission_payload(
        {
            "brand_name": "DifferentBrand FeverAid",
            "generic_name": "Paracetamol",
            "strength": "500 mg",
            "dosage_form": "Tablet",
        }
    )
    brand_matches = find_duplicate_candidates(other_brand)
    assert all(m["match_type"] != "exact_structured" for m in brand_matches)


@pytest.mark.django_db
def test_submission_pipeline_and_admin_review_queue():
    call_command("seed_initial_data")
    admin_user = User.objects.create_superuser(
        username="cat_admin",
        email="catadmin@example.com",
        phone="9999999988",
        password="StrongPassword123!",
        is_platform_admin=True,
    )
    owner = User.objects.create_user(
        username="sub_owner",
        email="subowner@example.com",
        phone="9876543250",
        password="StrongPassword123!",
    )
    Pharmacy.objects.create(
        owner=owner,
        pharmacy_name="Submit Pharmacy",
        slug="submit-pharmacy",
        contact_number="9876543250",
        address_line_1="Main St",
        city="Delhi",
        district="Central Delhi",
        state_code="07",
        pincode="110001",
    )

    owner_client = APIClient()
    owner_client.force_authenticate(user=owner)

    # Submit a brand-new medicine (triggers Celery eager task)
    res = owner_client.post(
        "/api/v1/catalogue/submissions/",
        {
            "source_type": "pharmacy_submission",
            "raw_data": {
                "brand_name": "GastroRelief 40",
                "generic_name": "Pantoprazole",
                "strength": "40mg",
                "dosage_form": "tab",
                "manufacturer": "Sun Example Labs Pvt Ltd",
                "pack_size": 15,
                "pack_unit": "tablet",
            },
        },
        format="json",
    )
    assert res.status_code == 201
    submission_id = res.data["id"]

    # Fetch submission: processed synchronously via eager Celery
    detail = owner_client.get(f"/api/v1/catalogue/submissions/{submission_id}/")
    assert detail.status_code == 200
    assert detail.data["status"] == "pending_review"
    assert detail.data["normalized_data"]["dosage_form"] == "Tablet"
    assert detail.data["normalized_data"]["strength"] == "40 mg"
    assert Decimal(detail.data["confidence_score"]) >= Decimal("0.9500")

    # Non-admin cannot access review queue
    assert owner_client.get("/api/v1/catalogue/review-queue/").status_code == 403

    # Admin sees submission in queue and approves it -> creates Medicine + Variant + MedicineRevision + CatalogueReview
    admin_client = APIClient()
    admin_client.force_authenticate(user=admin_user)
    queue = admin_client.get("/api/v1/catalogue/review-queue/")
    assert queue.status_code == 200
    assert any(item["id"] == submission_id for item in queue.data["data"])

    approve = admin_client.post(
        f"/api/v1/catalogue/review/{submission_id}/approve/",
        {"notes": "Verified against pack label"},
        format="json",
    )
    assert approve.status_code == 200
    med_id = approve.data["data"]["medicine"]["id"]
    assert Medicine.objects.filter(id=med_id, catalogue_status="verified").exists()
    assert MedicineRevision.objects.filter(medicine_id=med_id, version=1).exists()
    assert CatalogueReview.objects.filter(submission_id=submission_id, decision="approved").exists()


@pytest.mark.django_db
def test_scheduled_celery_tasks():
    call_command("seed_initial_data")
    owner = User.objects.create_user(
        username="task_owner",
        email="taskowner@example.com",
        phone="9876543260",
        password="StrongPassword123!",
    )
    pharmacy = Pharmacy.objects.create(
        owner=owner,
        pharmacy_name="Task Pharmacy",
        slug="task-pharmacy",
        contact_number="9876543260",
        address_line_1="Main St",
        city="Pune",
        district="Pune",
        state_code="27",
        pincode="411001",
    )
    # 1. Expiring & already-expired compliance docs
    PharmacyDocument.objects.create(
        pharmacy=pharmacy,
        document_type="retail_drug_license",
        file_key="private/expired.pdf",
        expiry_date=date.today() - timedelta(days=2),
        verification_status=PharmacyDocument.Status.VERIFIED,
    )
    PharmacyDocument.objects.create(
        pharmacy=pharmacy,
        document_type="shop_establishment",
        file_key="private/soon.pdf",
        expiry_date=date.today() + timedelta(days=10),
        verification_status=PharmacyDocument.Status.VERIFIED,
    )
    doc_result = check_expiring_documents(days_ahead=30)
    assert doc_result == {"expired_marked": 1, "alerts_created": 1}
    # Idempotent re-run creates zero duplicate alerts
    assert check_expiring_documents(days_ahead=30)["alerts_created"] == 0

    # 2. Low stock & expiring batch alerts
    variant = MedicineVariant.objects.get()
    tax = TaxCategory.objects.get(hsn_code="3004")
    inv = PharmacyInventory.objects.create(
        pharmacy=pharmacy,
        medicine_variant=variant,
        mrp=Decimal("55.00"),
        selling_price=Decimal("45.00"),
        tax_category=tax,
        low_stock_threshold=10,
    )
    InventoryBatch.objects.create(
        inventory=inv,
        batch_number="SOON-01",
        expiry_date=date.today() + timedelta(days=15),
        quantity_received=5,
        quantity_available=5,
    )
    inv_result = check_low_stock_and_expiry(days_ahead=30)
    assert inv_result == {"low_stock_alerts": 1, "expiry_alerts": 1}
    assert Notification.objects.filter(recipient=owner).count() == 3

    # 3. Subscription reconciliation
    plan = SubscriptionPlan.objects.get(slug="starter")
    sub = PharmacySubscription.objects.create(
        pharmacy=pharmacy,
        plan=plan,
        billing_cycle=PharmacySubscription.BillingCycle.MONTHLY,
        status=PharmacySubscription.Status.ACTIVE,
        current_period_end=timezone.now() - timedelta(days=1),
        grace_period_end=timezone.now() + timedelta(days=5),
    )
    sub_result = reconcile_subscription_statuses()
    assert sub_result["moved_to_past_due"] == 1
    sub.refresh_from_db()
    assert sub.status == PharmacySubscription.Status.PAST_DUE
