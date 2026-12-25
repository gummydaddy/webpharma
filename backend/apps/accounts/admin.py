from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import OTPVerification, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "phone", "email_verified", "phone_verified", "is_platform_admin", "is_active")
    list_filter = ("is_platform_admin", "email_verified", "phone_verified", "is_active")
    search_fields = ("email", "phone", "username")
    ordering = ("-created_at",)
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Platform", {"fields": ("phone", "email_verified", "phone_verified", "is_platform_admin")}),
    )


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):
    list_display = ("user", "purpose", "expires_at", "verified_at", "attempts", "created_at")
    list_filter = ("purpose",)
    readonly_fields = ("code_hash", "created_at")
