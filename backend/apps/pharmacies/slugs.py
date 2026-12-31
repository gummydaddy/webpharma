import re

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


def is_valid_subdomain_slug(slug: str) -> bool:
    """Whether the given value is a usable pharmacy subdomain label."""
    if not slug or len(slug) > SLUG_MAX_LENGTH:
        return False
    if slug in RESERVED_SLUGS:
        return False
    return bool(DNS_LABEL_RE.match(slug))


def normalize_slug_base(name: str) -> str:
    """Build a DNS-label-safe slug base from a pharmacy name."""
    base = slugify(name) or "pharmacy"
    base = re.sub(r"-+", "-", base).strip("-") or "pharmacy"
    if base in RESERVED_SLUGS:
        base = f"{base}-pharmacy"
    base = base[:SLUG_MAX_LENGTH].rstrip("-") or "pharmacy"
    return base


def build_candidate(base: str, counter: int) -> str:
    if counter <= 1:
        return base[:SLUG_MAX_LENGTH].rstrip("-")
    suffix = f"-{counter}"
    trimmed = base[: SLUG_MAX_LENGTH - len(suffix)].rstrip("-") or "pharmacy"
    return f"{trimmed}{suffix}"
