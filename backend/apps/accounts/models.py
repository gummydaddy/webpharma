from django.contrib.auth.models import AbstractUser
from django.db import models

from common.models import TimestampedModel, UUIDModel
from common.validators import validate_indian_phone


class User(UUIDModel, TimestampedModel, AbstractUser):
    """Custom user model supporting pharmacy owners, staff, and platform admins."""

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, unique=True, validators=[validate_indian_phone])
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    is_platform_admin = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "phone"]

    class Meta:
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["is_platform_admin"]),
        ]

    def __str__(self) -> str:
        return self.email


class OTPVerification(UUIDModel, models.Model):
    """Stores hashed OTPs separately from the user record with expiry and attempt limits."""

    class Purpose(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        LOGIN = "login", "Login"
        PHONE_CHANGE = "phone_change", "Phone Change"
        PASSWORD_RESET = "password_reset", "Password Reset"

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="otp_records",
    )
    purpose = models.CharField(max_length=30, choices=Purpose.choices)
    code_hash = models.CharField(max_length=255)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    invalidated_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "purpose", "expires_at"]),
        ]

    def __str__(self) -> str:
        return f"OTP({self.purpose}) for {self.user_id}"
