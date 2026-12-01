"""One-time refresh consumption failure semantics."""

from papilio.errors.exceptions import UnAuthorizedException

from src.apps.core.access.tokens.domain.models.db import RefreshUseModel


class RefreshValidator:
    @staticmethod
    def validate_refresh_consumption(
        inserted: RefreshUseModel | None,
    ) -> RefreshUseModel:
        """Reject an identity whose consumption was already recorded.

        Args:
            inserted: Actual atomic PostgreSQL insertion outcome.

        Returns:
                The consumed record for the winner.

        Raises:
            UnAuthorizedException: This credential was already consumed.
        """
        if inserted is None:
            raise UnAuthorizedException(
                message="Refresh token was already used",
                message_code="refresh_token_used",
            )
        return inserted
