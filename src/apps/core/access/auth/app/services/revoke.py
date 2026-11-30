"""Coordinate session revocation and its audit events."""

from uuid import UUID

from papilio.infra.db.tools.decorators import transactional

from src.apps.core.access.audit.app.interfaces.records import IAuditWriter
from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.models.events import AuditEvent
from src.apps.core.access.auth.app.interfaces.services import ISessionService
from src.apps.core.access.auth.domain.models.db import SessionModel
from src.apps.core.access.auth.domain.models.identity import AdminIdentity


class SessionRevokeService:
    def __init__(self, sessions: ISessionService, audit: IAuditWriter) -> None:
        """Bind storage and audit operations in the same request.

        Args:
            sessions: Authoritative administrator session service.
            audit: Writer on the same PostgreSQL UoW.

        Returns:
            None.
        """
        self.sessions = sessions
        self.audit = audit

    @transactional
    async def revoke(self, user_id: int, id: UUID) -> SessionModel | None:
        """Close one owned active session and append its audit event.

        Args:
            user_id: Verified owner account.
            id: Session UUID.

        Returns:
            The active session that was closed, if any.
        """
        revoked = await self.sessions.revoke(user_id, id)
        if revoked is not None:
            await self.audit.record(
                user_id, AuditEvent(AuditAction.SESSION_REVOKE, id)
            )
        return revoked


class SessionRevokeOthersService:
    def __init__(self, sessions: ISessionService, audit: IAuditWriter) -> None:
        """Bind session records and audit on the same request."""
        self.sessions = sessions
        self.audit = audit

    @transactional
    async def revoke_others(
        self, identity: AdminIdentity
    ) -> tuple[SessionModel, ...]:
        """Close other active sessions for this account.

        Args:
            identity: Authenticated account and session to preserve.

        Returns:
            The other active sessions that were closed.
        """
        revoked = await self.sessions.revoke_others(
            identity.user_id, identity.session_id
        )
        if revoked:
            await self.audit.record(
                identity.user_id,
                AuditEvent(
                    AuditAction.SESSION_REVOKE_OTHERS,
                    identity.user_id,
                    count=len(revoked),
                ),
            )
        return revoked
