from rest_framework import generics, serializers

from common.permissions import IsPlatformAdmin

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor_email",
            "pharmacy",
            "action",
            "entity_type",
            "entity_id",
            "previous_state",
            "new_state",
            "ip_address",
            "created_at",
        )


class AdminAuditLogListView(generics.ListAPIView):
    queryset = AuditLog.objects.select_related("actor", "pharmacy").all()
    serializer_class = AuditLogSerializer
    permission_classes = (IsPlatformAdmin,)
    filterset_fields = ("action", "entity_type", "pharmacy")
    ordering_fields = ("created_at",)
