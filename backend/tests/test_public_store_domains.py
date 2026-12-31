import importlib

import pytest
from django.test import override_settings

from apps.accounts.models import User
from apps.accounts.services import _generate_unique_slug
from apps.pharmacies.models import Pharmacy
from apps.pharmacies.slugs import (
    SLUG_MAX_LENGTH,
    is_valid_subdomain_slug,
    normalize_slug_base,
)
from apps.public_store.views import build_public_store_url


def _create_pharmacy(owner_index: int, name: str, slug: str) -> Pharmacy:
    owner = User.objects.create_user(
        username=f"owner{owner_index}",
        email=f"owner{owner_index}@example.com",
        phone=f"98765432{owner_index:02d}",
        password="StrongPassword123!",
    )
    return Pharmacy.objects.create(
        owner=owner,
        pharmacy_name=name,
        slug=slug,
        contact_number="9876543210",
        address_line_1="Main St",
        city="Lucknow",
        district="Lucknow",
        state_code="09",
        pincode="226001",
    )


@pytest.mark.django_db
def test_generate_unique_slug_limits_length():
    long_name = "A " * 80
    slug = _generate_unique_slug(long_name)
    assert len(slug) <= SLUG_MAX_LENGTH
    assert is_valid_subdomain_slug(slug)


@pytest.mark.django_db
def test_generate_unique_slug_avoids_reserved_names():
    slug = _generate_unique_slug("admin")
    assert slug == "admin-pharmacy"


@pytest.mark.django_db
def test_generate_unique_slug_handles_collisions_and_hyphens():
    _create_pharmacy(1, "City Medical Store", "city-medical-store")
    slug = _generate_unique_slug("City  Medical  Store")
    assert slug == "city-medical-store-2"

    generated = _generate_unique_slug("New Super Store")
    assert generated == "new-super-store"
    assert normalize_slug_base("New Super Store") == "new-super-store"


def test_is_valid_subdomain_slug_rules():
    assert is_valid_subdomain_slug("city-medical-store") is True
    assert is_valid_subdomain_slug("admin") is False
    assert is_valid_subdomain_slug("-leading") is False
    assert is_valid_subdomain_slug("Uppercase") is False
    assert is_valid_subdomain_slug("a" * 64) is False


@pytest.mark.django_db
def test_migration_normalizes_existing_invalid_slugs():
    _create_pharmacy(10, "Admin Pharmacy", "admin")
    _create_pharmacy(11, "Bad Chars Store", "Bad_Chars!!")
    _create_pharmacy(12, "Collision One", "collision")
    _create_pharmacy(13, "Collision", "Collision One")

    migration = importlib.import_module("apps.pharmacies.migrations.0002_normalize_slug_and_shrink")
    from django.apps import apps as django_apps

    migration.normalize_existing_slugs(django_apps, None)

    slugs = list(Pharmacy.objects.values_list("slug", flat=True))
    assert len(slugs) == len(set(slugs))
    for slug in slugs:
        assert is_valid_subdomain_slug(slug), slug
    assert Pharmacy.objects.get(pharmacy_name="Admin Pharmacy").slug != "admin"


@pytest.mark.django_db
def test_build_public_store_url_prefers_root_domain():
    with override_settings(PUBLIC_STORE_ROOT_DOMAIN="webpharmacy.socyfie.com", PUBLIC_STORE_BASE_URL=""):
        assert build_public_store_url("city-medical") == "https://city-medical.webpharmacy.socyfie.com/"


@pytest.mark.django_db
def test_build_public_store_url_falls_back_to_base_url():
    with override_settings(PUBLIC_STORE_ROOT_DOMAIN="", PUBLIC_STORE_BASE_URL="https://webpharmacy.socyfie.com"):
        assert build_public_store_url("city-medical") == "https://webpharmacy.socyfie.com/store/city-medical/"
