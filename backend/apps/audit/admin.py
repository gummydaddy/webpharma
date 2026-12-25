from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "entity_type", "entity_id", "actor", "pharmacy", "created_at")
    list_filter = ("action", "entity_type")
    readonly_fields = (
        "actor",
        "pharmacy",
        "action",
        "entity_type",
        "entity_id",
        "previous_state",
        "new_state",
        "ip_address",
        "user_agent",
        "created_at",
    )
