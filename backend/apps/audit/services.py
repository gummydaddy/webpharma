from typing import Any

from apps.audit.models import AuditLog


def _get_client_ip(request) -> str | None:
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    *,
    action: str,
    entity_type: str,
    entity_id: Any,
    actor=None,
    pharmacy=None,
    previous_state: dict | None = None,
    new_state: dict | None = None,
    request=None,
) -> AuditLog:
    """Records an immutable audit trail entry without storing secrets/OTPs/passwords."""
    return AuditLog.objects.create(
        actor=actor if actor and getattr(actor, "is_authenticated", False) else None,
        pharmacy=pharmacy,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        previous_state=previous_state,
        new_state=new_state,
        ip_address=_get_client_ip(request),
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:500] if request else ""),
    )
