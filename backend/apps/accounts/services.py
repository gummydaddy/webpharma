import secrets
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import OTPVerification, User
from apps.audit.services import log_audit_event
from apps.pharmacies.models import Pharmacy, PublicStoreSettings
from apps.pharmacies.slugs import build_candidate, normalize_slug_base

OTP_EXPIRY_MINUTES = 10
MAX_OTP_ATTEMPTS = 5


def _generate_unique_slug(name: str) -> str:
    base = normalize_slug_base(name)
    counter = 1
    candidate = build_candidate(base, counter)
    while Pharmacy.all_objects.filter(slug=candidate).exists():
        counter += 1
        candidate = build_candidate(base, counter)
    return candidate


@transaction.atomic
def register_pharmacy_owner(
    *,
    full_name: str,
    email: str,
    phone: str,
    password: str,
    pharmacy_name: str,
    state_code: str,
    request=None,
) -> tuple[User, Pharmacy]:
    """Creates a user account and a draft pharmacy atomically (neither auto-approved)."""
    parts = full_name.strip().split(" ", 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""

    user = User.objects.create_user(
        username=email.lower(),
        email=email.lower(),
        phone=phone,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )

    pharmacy = Pharmacy.objects.create(
        owner=user,
        pharmacy_name=pharmacy_name.strip(),
        slug=_generate_unique_slug(pharmacy_name),
        contact_number=phone,
        email=email.lower(),
        address_line_1="",
        city="",
        district="",
        state_code=state_code,
        pincode="000000",
        verification_status=Pharmacy.Status.DRAFT,
        is_public=False,
    )
    PublicStoreSettings.objects.create(pharmacy=pharmacy)

    log_audit_event(
        action="pharmacy_owner_registered",
        entity_type="Pharmacy",
        entity_id=pharmacy.id,
        actor=user,
        pharmacy=pharmacy,
        new_state={"pharmacy_name": pharmacy.pharmacy_name, "verification_status": pharmacy.verification_status},
        request=request,
    )
    return user, pharmacy


@transaction.atomic
def issue_otp(*, user: User, purpose: str) -> tuple[OTPVerification, str]:
    """Invalidates previous unverified OTPs for this purpose and issues a new hashed OTP."""
    now = timezone.now()
    OTPVerification.objects.filter(
        user=user,
        purpose=purpose,
        verified_at__isnull=True,
        invalidated_at__isnull=True,
    ).update(invalidated_at=now)

    raw_code = f"{secrets.randbelow(1_000_000):06d}"
    otp = OTPVerification.objects.create(
        user=user,
        purpose=purpose,
        code_hash=make_password(raw_code),
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
    )
    return otp, raw_code


@transaction.atomic
def verify_otp(*, user: User, purpose: str, code: str) -> bool:
    """Verifies a hashed OTP with expiry and max-attempt enforcement."""
    now = timezone.now()
    otp = (
        OTPVerification.objects.select_for_update()
        .filter(
            user=user,
            purpose=purpose,
            verified_at__isnull=True,
            invalidated_at__isnull=True,
        )
        .order_by("-created_at")
        .first()
    )
    if otp is None:
        return False
    if otp.expires_at <= now or otp.attempts >= MAX_OTP_ATTEMPTS:
        otp.invalidated_at = now
        otp.save(update_fields=["invalidated_at"])
        return False

    otp.attempts += 1
    if not check_password(code, otp.code_hash):
        if otp.attempts >= MAX_OTP_ATTEMPTS:
            otp.invalidated_at = now
            otp.save(update_fields=["attempts", "invalidated_at"])
        else:
            otp.save(update_fields=["attempts"])
        return False

    otp.verified_at = now
    otp.save(update_fields=["attempts", "verified_at"])

    if purpose in (OTPVerification.Purpose.REGISTRATION, OTPVerification.Purpose.PHONE_CHANGE):
        user.phone_verified = True
        user.save(update_fields=["phone_verified"])
    return True
