import re

from django.core.exceptions import ValidationError

INDIAN_PHONE_RE = re.compile(r"^(?:\+91)?[6-9]\d{9}$")
PINCODE_RE = re.compile(r"^[1-9]\d{5}$")
GSTIN_RE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}Z[A-Z\d]{1}$")
PAN_RE = re.compile(r"^[A-Z]{5}\d{4}[A-Z]{1}$")
STATE_CODE_RE = re.compile(r"^\d{2}$")


def validate_indian_phone(value: str) -> None:
    cleaned = re.sub(r"[\s-]", "", value)
    if not INDIAN_PHONE_RE.match(cleaned):
        raise ValidationError("Enter a valid 10-digit Indian mobile number (optionally prefixed with +91).")


def validate_pincode(value: str) -> None:
    if not PINCODE_RE.match(value):
        raise ValidationError("Enter a valid 6-digit Indian pincode.")


def validate_gstin(value: str) -> None:
    if not value:
        return
    if not GSTIN_RE.match(value.upper()):
        raise ValidationError("Enter a valid 15-character GSTIN.")


def validate_pan(value: str) -> None:
    if not value:
        return
    if not PAN_RE.match(value.upper()):
        raise ValidationError("Enter a valid 10-character PAN.")


def validate_state_code(value: str) -> None:
    if not STATE_CODE_RE.match(value):
        raise ValidationError("Enter a valid 2-digit Indian state code (e.g. '09', '27').")
