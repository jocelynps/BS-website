"""Admin audit logging. The only way application code should write AdminAuditLog rows."""
from apps.accounts.models import AdminAuditLog


def log_admin_action(operator, target_type, target_id, action, detail=None):
    """Append one audit entry. `operator` may be None for system actions (e.g. seeding)."""
    return AdminAuditLog.objects.create(
        operator=operator,
        target_type=target_type,
        target_id="" if target_id is None else str(target_id),
        action=action,
        detail=detail or {},
    )
