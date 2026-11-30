"""Audit events for completed role scope changes."""

from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.models.events import AuditEvent
from src.apps.core.access.roles.domain.models.db import RoleScopeModel


class RoleScopeMapper:
    @staticmethod
    def event(action: AuditAction, row: RoleScopeModel) -> AuditEvent:
        """Capture the exact assignment returned by the mutation."""
        return AuditEvent(
            action,
            row.id,
            role_id=row.role_id,
            scope_id=row.scope_id,
            permissions=row.permissions,
        )
