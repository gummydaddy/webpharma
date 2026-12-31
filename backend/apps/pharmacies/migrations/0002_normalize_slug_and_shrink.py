import re

from django.db import migrations, models
from django.utils.text import slugify

SLUG_MAX_LENGTH = 63
RESERVED_SLUGS = frozenset(
    {
        "www",
        "app",
        "admin",
        "api",
        "dashboard",
        "login",
        "register",
        "store",
        "static",
        "cdn",
        "mail",
        "support",
        "billing",
        "status",
        "docs",
    }
)
DNS_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def _is_valid_slug(slug: str) -> bool:
    if not slug or len(slug) > SLUG_MAX_LENGTH:
        return False
    if slug in RESERVED_SLUGS:
        return False
    return bool(DNS_LABEL_RE.match(slug))


def normalize_existing_slugs(apps, schema_editor):
    Pharmacy = apps.get_model("pharmacies", "Pharmacy")
    pharmacies = list(Pharmacy.objects.all().order_by("created_at", "id"))
    taken = {p.slug for p in pharmacies if p.slug}

    for pharmacy in pharmacies:
        current = (pharmacy.slug or "").strip().lower()
        if _is_valid_slug(current):
            continue

        base = slugify(pharmacy.pharmacy_name) or "pharmacy"
        base = re.sub(r"-+", "-", base).strip("-") or "pharmacy"
        if base in RESERVED_SLUGS:
            base = f"{base}-pharmacy"
        base = base[:SLUG_MAX_LENGTH].rstrip("-") or "pharmacy"

        counter = 1
        candidate = base
        while candidate in taken:
            counter += 1
            suffix = f"-{counter}"
            trimmed = base[: SLUG_MAX_LENGTH - len(suffix)].rstrip("-") or "pharmacy"
            candidate = f"{trimmed}{suffix}"

        if candidate != pharmacy.slug:
            pharmacy.slug = candidate
            pharmacy.save(update_fields=["slug"])
        taken.add(candidate)


class Migration(migrations.Migration):

    dependencies = [
        ("pharmacies", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(normalize_existing_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="pharmacy",
            name="slug",
            field=models.SlugField(max_length=63, unique=True),
        ),
    ]
