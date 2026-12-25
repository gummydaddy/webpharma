from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from common.validators import validate_indian_phone, validate_state_code

from .models import OTPVerification, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "phone",
            "first_name",
            "last_name",
            "email_verified",
            "phone_verified",
            "is_platform_admin",
            "created_at",
        )
        read_only_fields = ("id", "email_verified", "phone_verified", "is_platform_admin", "created_at")


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=15, validators=[validate_indian_phone])
    password = serializers.CharField(write_only=True, min_length=10, validators=[validate_password])
    pharmacy_name = serializers.CharField(max_length=255)
    state_code = serializers.CharField(max_length=2, validators=[validate_state_code])

    def validate_email(self, value):
        lower = value.lower()
        if User.objects.filter(email=lower).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return lower

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("An account with this phone number already exists.")
        return value


class SendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    purpose = serializers.ChoiceField(choices=OTPVerification.Purpose.choices)


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    purpose = serializers.ChoiceField(choices=OTPVerification.Purpose.choices)
    code = serializers.CharField(min_length=6, max_length=6)
