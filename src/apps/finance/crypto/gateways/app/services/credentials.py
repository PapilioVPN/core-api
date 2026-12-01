"""Read the current credentials for an active provider account."""

from pydantic import SecretStr

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
)
from src.apps.finance.crypto.gateways.app.validators.credentials import (
    CredentialValidator,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind


class GatewayCredentialService:
    def __init__(
        self,
        configs: IConfigService,
        codec: IGatewayConfigCodec,
    ) -> None:
        self.configs = configs
        self.codec = codec

    async def get(self, gateway_id: int, kind: GatewayKind) -> SecretStr:
        """Resolve the current API key for the requested gateway kind.

        Args:
            gateway_id: Selected provider account identity.
            kind: Provider used by the caller.

        Returns:
            The API key for the active account.

        Raises:
            ValidationException: The account or credentials are unavailable.
        """
        config = await self.configs.find_for_gateway(
            gateway_id, kind, is_active=True
        )
        record = CredentialValidator.config(config)
        key = self.codec.open(record.config)
        api_key = CredentialValidator.key(key)
        return api_key

    async def api_key(
        self, gateway_id: int, kind: GatewayKind
    ) -> SecretStr | None:
        """Read the key of an existing account for a provider callback."""
        config = await self.configs.find_for_gateway(gateway_id, kind)
        key = self.codec.open(config.config) if config is not None else None
        return key

    async def api_keys(self, gateway_ids: set[int]) -> dict[int, SecretStr]:
        """Resolve existing API keys by their issuing account.

        Args:
            gateway_ids: Distinct account IDs in the selected payment group.

        Returns:
            Usable API keys indexed by account ID.
        """
        configs = await self.configs.find_many(gateway_ids)
        keys = {
            config.gateway_id: key
            for config in configs
            if (key := self.codec.open(config.config)) is not None
        }
        return keys

    async def webhook(
        self, gateway_id: int, kind: GatewayKind
    ) -> SecretStr | None:
        """Resolve the signing secret for the addressed provider account.

        Args:
            gateway_id: Account identity from the callback path.
            kind: Expected provider for that path.

        Returns:
            The existing signing secret, or None if unavailable.
        """
        config = await self.configs.find_for_gateway(gateway_id, kind)
        secret = (
            self.codec.open_webhook(config.config)
            if config is not None
            else None
        )
        return secret
