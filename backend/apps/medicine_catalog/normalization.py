import re
from decimal import Decimal, InvalidOperation

DOSAGE_FORM_ALIASES = {
    "tab": "Tablet",
    "tabs": "Tablet",
    "tablet": "Tablet",
    "tablets": "Tablet",
    "cap": "Capsule",
    "caps": "Capsule",
    "capsule": "Capsule",
    "capsules": "Capsule",
    "syr": "Syrup",
    "syrup": "Syrup",
    "susp": "Suspension",
    "suspension": "Suspension",
    "inj": "Injection",
    "injection": "Injection",
    "oint": "Ointment",
    "ointment": "Ointment",
    "crm": "Cream",
    "cream": "Cream",
    "gel": "Gel",
    "drop": "Drops",
    "drops": "Drops",
    "sol": "Solution",
    "solution": "Solution",
    "inh": "Inhaler",
    "inhaler": "Inhaler",
}

MANUFACTURER_SUFFIXES = re.compile(
    r"\b(private limited|pvt\.?\s*ltd\.?|limited|ltd\.?|llp|inc\.?|pharmaceuticals?|pharma|laboratories?|labs?)\b",
    re.IGNORECASE,
)

STRENGTH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(mcg|mg|g|gm|ml|iu|%)", re.IGNORECASE)


def normalize_text(value: str) -> str:
    """Lowercases, strips punctuation noise, and collapses whitespace."""
    if not value:
        return ""
    cleaned = re.sub(r"[^a-zA-Z0-9\s.%]", " ", value.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_dosage_form(value: str) -> str:
    if not value:
        return ""
    key = normalize_text(value)
    return DOSAGE_FORM_ALIASES.get(key, value.strip().title())


def normalize_manufacturer_name(value: str) -> str:
    if not value:
        return ""
    stripped = MANUFACTURER_SUFFIXES.sub(" ", value)
    return normalize_text(stripped.replace(".", " "))


def parse_strength(value: str) -> dict | None:
    """Parses strings like '500mg', '500 mg', or '0.5 g' into canonical value + unit."""
    if not value:
        return None
    match = STRENGTH_RE.search(value)
    if not match:
        return None
    raw_num, raw_unit = match.group(1), match.group(2).lower()
    try:
        num = Decimal(raw_num)
    except InvalidOperation:
        return None

    unit = "g" if raw_unit == "gm" else raw_unit
    # Convert fractional grams to mg for canonical matching (e.g. 0.5 g -> 500 mg)
    if unit == "g" and num < 1:
        num = num * Decimal("1000")
        unit = "mg"

    normalized_num = num.normalize()
    val_str = format(normalized_num, "f")
    return {"value": val_str, "unit": unit, "canonical": f"{val_str} {unit}"}


def normalize_submission_payload(raw_data: dict) -> dict:
    """Produces a normalized representation of a raw catalogue submission dict."""
    brand = (raw_data.get("brand_name") or "").strip()
    generic = (raw_data.get("generic_name") or "").strip()
    dosage_form = normalize_dosage_form(raw_data.get("dosage_form") or "")
    manufacturer = (raw_data.get("manufacturer") or "").strip()
    strength_raw = (raw_data.get("strength") or "").strip()
    parsed_strength = parse_strength(strength_raw) or parse_strength(generic) or parse_strength(brand)
    barcode = (raw_data.get("barcode") or "").strip()

    # Strip embedded strength/dosage noise from generic name for cleaner matching
    norm_generic = normalize_text(generic)
    for alias in ("tablet", "tablets", "tab", "tabs", "capsule", "capsules", "cap", "caps"):
        norm_generic = re.sub(rf"\b{alias}\b", "", norm_generic)
    norm_generic = re.sub(r"\d+(?:\.\d+)?\s*(?:mcg|mg|g|gm|ml|iu|%)", "", norm_generic)
    norm_generic = re.sub(r"\s+", " ", norm_generic).strip()

    return {
        "brand_name": brand,
        "normalized_brand_name": normalize_text(brand),
        "generic_name": generic,
        "normalized_generic_name": norm_generic,
        "dosage_form": dosage_form,
        "manufacturer": manufacturer,
        "normalized_manufacturer": normalize_manufacturer_name(manufacturer),
        "strength": parsed_strength["canonical"] if parsed_strength else strength_raw,
        "strength_parsed": parsed_strength,
        "barcode": barcode,
        "pack_size": raw_data.get("pack_size"),
        "pack_unit": (raw_data.get("pack_unit") or "").strip().lower(),
    }
