import hashlib
import hmac
import json
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import issue_otp, verify_otp
from apps.inventory.models import InventoryBatch, StockMovement
from apps.inventory.services import allocate_batches_fefo
from apps.medicine_catalog.models import MedicineVariant
from apps.pharmacies.models import Pharmacy
from apps.subscriptions.models import PharmacySubscription, SubscriptionPayment
from apps.taxation.models import TaxCategory


def _sign_webhook(body_bytes: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()


@pytest.mark.django_db
def test_two_pharmacy_pilot_e2e_and_tenant_isolation(monkeypatch):
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "test-webhook-secret")
    call_command("seed_initial_data")

    admin_user = User.objects.create_superuser(
        username="admin",
        email="admin@example.com",
        phone="9999999999",
        password="StrongPassword123!",
        is_platform_admin=True,
    )
    tax = TaxCategory.objects.get(hsn_code="3004")

    client_a = APIClient()
    res_a = client_a.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Rahul Sharma",
            "email": "rahul@pharmacya.com",
            "phone": "9876543210",
            "password": "StrongPassword123!",
            "pharmacy_name": "City Medical A",
            "state_code": "09",
        },
        format="json",
    )
    assert res_a.status_code == 201
    token_a = res_a.data["data"]["tokens"]["access"]
    pharmacy_a_id = res_a.data["data"]["pharmacy_id"]
    slug_a = res_a.data["data"]["pharmacy_slug"]
    client_a.credentials(HTTP_AUTHORIZATION=f"Bearer {token_a}")

    client_b = APIClient()
    res_b = client_b.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Anita Verma",
            "email": "anita@pharmacyb.com",
            "phone": "9876543211",
            "password": "StrongPassword123!",
            "pharmacy_name": "Care Medical B",
            "state_code": "27",
        },
        format="json",
    )
    assert res_b.status_code == 201
    token_b = res_b.data["data"]["tokens"]["access"]
    slug_b = res_b.data["data"]["pharmacy_slug"]
    client_b.credentials(HTTP_AUTHORIZATION=f"Bearer {token_b}")

    # Upload compliance doc for Pharmacy A and verify as admin
    doc_res = client_a.post(
        "/api/v1/compliance/documents/",
        {
            "document_type": "retail_drug_license",
            "document_number": "UP-DL-2026-001",
            "file_key": "private/pharmacy-documents/a-license.pdf",
        },
        format="json",
    )
    assert doc_res.status_code == 201
    doc_id = doc_res.data["id"]

    # Pharmacy B cannot view Pharmacy A's document
    assert client_b.get(f"/api/v1/compliance/documents/{doc_id}/").status_code == 404

    admin_client = APIClient()
    admin_client.force_authenticate(user=admin_user)
    verify_res = admin_client.post(f"/api/v1/admin/compliance/{doc_id}/verify/", {}, format="json")
    assert verify_res.status_code == 200
    assert verify_res.data["data"]["verification_status"] == "verified"

    # Subscription checkout + signed webhook activation (plus duplicate idempotency test)
    checkout_res = client_a.post(
        "/api/v1/subscriptions/checkout/",
        {"plan_slug": "starter", "billing_cycle": "monthly"},
        format="json",
    )
    assert checkout_res.status_code == 201
    sub_id = checkout_res.data["data"]["id"]

    webhook_payload = json.dumps(
        {
            "event_id": "evt_001",
            "event_type": "payment.captured",
            "provider": "razorpay",
            "payload": {
                "subscription_id": sub_id,
                "provider_payment_id": "pay_001",
                "amount": "499.00",
                "currency": "INR",
            },
        }
    ).encode("utf-8")

    # Invalid signature rejected
    bad_wh = APIClient().post(
        "/api/v1/webhooks/payment-provider/",
        data=webhook_payload,
        content_type="application/json",
        HTTP_X_WEBHOOK_SIGNATURE="invalid",
    )
    assert bad_wh.status_code == 401

    good_sig = _sign_webhook(webhook_payload, "test-webhook-secret")
    wh1 = APIClient().post(
        "/api/v1/webhooks/payment-provider/",
        data=webhook_payload,
        content_type="application/json",
        HTTP_X_WEBHOOK_SIGNATURE=good_sig,
    )
    assert wh1.status_code == 200
    assert wh1.data["data"]["duplicate"] is False

    # Replay same webhook event -> ignored idempotently
    wh2 = APIClient().post(
        "/api/v1/webhooks/payment-provider/",
        data=webhook_payload,
        content_type="application/json",
        HTTP_X_WEBHOOK_SIGNATURE=good_sig,
    )
    assert wh2.status_code == 200
    assert wh2.data["data"]["duplicate"] is True
    assert SubscriptionPayment.objects.count() == 1
    assert PharmacySubscription.objects.get(id=sub_id).status == PharmacySubscription.Status.ACTIVE

    # Both pharmacies search shared catalogue and select the exact same variant
    search_res = client_a.get("/api/v1/medicines/search/?q=paracetamol+500")
    assert search_res.status_code == 200
    medicine_id = search_res.data["data"][0]["id"]
    variant_id = search_res.data["data"][0]["variants"][0]["id"]

    # Pharmacies cannot PATCH the global medicine catalogue
    patch_med = client_a.patch(f"/api/v1/medicines/{medicine_id}/", {"generic_name": "Hacked"}, format="json")
    assert patch_med.status_code == 405

    # Pharmacy A adds inventory @ ₹45 with 20 units
    inv_a_res = client_a.post(
        "/api/v1/inventory/",
        {
            "medicine_variant": variant_id,
            "mrp": "55.00",
            "selling_price": "45.00",
            "purchase_price": "32.00",
            "tax_category": str(tax.id),
            "allow_public_display": True,
        },
        format="json",
    )
    assert inv_a_res.status_code == 201
    inv_a_id = inv_a_res.data["id"]

    batch_a_res = client_a.post(
        f"/api/v1/inventory/{inv_a_id}/batches/",
        {
            "batch_number": "A-001",
            "expiry_date": str(date.today() + timedelta(days=365)),
            "quantity_received": 20,
        },
        format="json",
    )
    assert batch_a_res.status_code == 201
    batch_a_id = batch_a_res.data["data"]["id"]

    # Pharmacy B adds the same central variant @ ₹48 with 12 units
    inv_b_res = client_b.post(
        "/api/v1/inventory/",
        {
            "medicine_variant": variant_id,
            "mrp": "55.00",
            "selling_price": "48.00",
            "purchase_price": "33.00",
            "tax_category": str(tax.id),
            "allow_public_display": True,
        },
        format="json",
    )
    assert inv_b_res.status_code == 201
    inv_b_id = inv_b_res.data["id"]

    batch_b_res = client_b.post(
        f"/api/v1/inventory/{inv_b_id}/batches/",
        {
            "batch_number": "B-001",
            "expiry_date": str(date.today() + timedelta(days=365)),
            "quantity_received": 12,
        },
        format="json",
    )
    assert batch_b_res.status_code == 201

    assert MedicineVariant.objects.count() == 1

    # Cross-pharmacy isolation
    assert client_a.get(f"/api/v1/inventory/{inv_b_id}/").status_code == 404
    assert client_b.get(f"/api/v1/inventory/{inv_a_id}/batches/").status_code == 404

    # Negative stock adjustment rejected
    neg_adj = client_a.post(
        f"/api/v1/inventory/batches/{batch_a_id}/adjust/",
        {"movement_type": "adjustment_out", "quantity_change": -25, "remarks": "Too much"},
        format="json",
    )
    assert neg_adj.status_code == 400

    # Expired batch rejected
    exp_batch = client_a.post(
        f"/api/v1/inventory/{inv_a_id}/batches/",
        {
            "batch_number": "EXP-001",
            "expiry_date": str(date.today() - timedelta(days=1)),
            "quantity_received": 5,
        },
        format="json",
    )
    assert exp_batch.status_code == 400

    # Valid adjustment creates immutable StockMovement
    ok_adj = client_a.post(
        f"/api/v1/inventory/batches/{batch_a_id}/adjust/",
        {"movement_type": "damage", "quantity_change": -3, "remarks": "Damaged strip"},
        format="json",
    )
    assert ok_adj.status_code == 200
    assert ok_adj.data["data"]["batch"]["quantity_available"] == 17
    assert StockMovement.objects.filter(batch_id=batch_a_id).count() == 2

    # Public store endpoints exclude purchase_price and expose QR SVG
    Pharmacy.objects.filter(id=pharmacy_a_id).update(is_public=True, verification_status=Pharmacy.Status.VERIFIED)
    pub_profile = APIClient().get(f"/api/v1/public/stores/{slug_a}/")
    assert pub_profile.status_code == 200
    assert pub_profile.data["data"]["is_verified"] is True

    pub_meds = APIClient().get(f"/api/v1/public/stores/{slug_a}/medicines/")
    assert pub_meds.status_code == 200
    assert "purchase_price" not in pub_meds.data["data"][0]

    qr_res = APIClient().get(f"/api/v1/public/stores/{slug_a}/qr/")
    assert qr_res.status_code == 200
    assert qr_res["Content-Type"] == "image/svg+xml"

    # Pharmacy B public profile is still private (is_public=False)
    assert APIClient().get(f"/api/v1/public/stores/{slug_b}/").status_code == 404


@pytest.mark.django_db
def test_otp_hashing_and_verification_rules():
    user = User.objects.create_user(
        username="otp_user",
        email="otp@example.com",
        phone="9876543220",
        password="StrongPassword123!",
    )
    otp, raw_code = issue_otp(user=user, purpose="registration")
    assert otp.code_hash != raw_code
    assert verify_otp(user=user, purpose="registration", code="000000" if raw_code != "000000" else "111111") is False
    assert verify_otp(user=user, purpose="registration", code=raw_code) is True
    user.refresh_from_db()
    assert user.phone_verified is True


@pytest.mark.django_db
def test_tax_calculate_endpoint_intra_and_inter_state():
    call_command("seed_initial_data")
    tax = TaxCategory.objects.get(hsn_code="3004")  # 12% GST
    client = APIClient()

    intra = client.post(
        "/api/v1/taxation/calculate/",
        {"tax_category_id": str(tax.id), "amount": "100.00", "intra_state": True},
        format="json",
    )
    assert intra.status_code == 200
    assert intra.data["data"]["cgst"] == "6.00"
    assert intra.data["data"]["sgst"] == "6.00"
    assert intra.data["data"]["igst"] == "0.00"
    assert intra.data["data"]["total"] == "112.00"

    inter = client.post(
        "/api/v1/taxation/calculate/",
        {"tax_category_id": str(tax.id), "amount": "100.00", "intra_state": False},
        format="json",
    )
    assert inter.status_code == 200
    assert inter.data["data"]["cgst"] == "0.00"
    assert inter.data["data"]["sgst"] == "0.00"
    assert inter.data["data"]["igst"] == "12.00"


@pytest.mark.django_db
def test_fefo_allocation_skips_expired_and_picks_earliest_expiry():
    call_command("seed_initial_data")
    variant = MedicineVariant.objects.get()
    tax = TaxCategory.objects.get(hsn_code="3004")
    owner = User.objects.create_user(
        username="fefo_owner",
        email="fefo@example.com",
        phone="9876543230",
        password="StrongPassword123!",
    )
    pharmacy = Pharmacy.objects.create(
        owner=owner,
        pharmacy_name="FEFO Store",
        slug="fefo-store",
        contact_number="9876543230",
        address_line_1="Main St",
        city="Lucknow",
        district="Lucknow",
        state_code="09",
        pincode="226001",
    )
    from apps.inventory.models import PharmacyInventory

    inv = PharmacyInventory.objects.create(
        pharmacy=pharmacy,
        medicine_variant=variant,
        mrp=Decimal("55.00"),
        selling_price=Decimal("45.00"),
        tax_category=tax,
    )
    InventoryBatch.objects.create(
        inventory=inv,
        batch_number="OLD-EXP",
        expiry_date=date.today() - timedelta(days=5),
        quantity_received=10,
        quantity_available=10,
    )
    soon = InventoryBatch.objects.create(
        inventory=inv,
        batch_number="SOON",
        expiry_date=date.today() + timedelta(days=30),
        quantity_received=5,
        quantity_available=5,
    )
    later = InventoryBatch.objects.create(
        inventory=inv,
        batch_number="LATER",
        expiry_date=date.today() + timedelta(days=180),
        quantity_received=10,
        quantity_available=10,
    )

    plan = allocate_batches_fefo(inv, 8)
    assert plan == [(soon, 5), (later, 3)]
