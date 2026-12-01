"""Read the current credentials for an active provider account."""

from pydantic import SecretStr

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
)
from src.apps.finance.crypto.gateways.app.interfaces.services import (
    IGatewayService,
)
from src.apps.finance.crypto.gateways.app.validators.credentials import (
    CredentialValidator,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind


class GatewayCredentialService:
    def __init__(
        self,
        gateways: IGatewayService,
        configs: IConfigService,
        codec: IGatewayConfigCodec,
    ) -> None:
        self.gateways = gateways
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
            NotFoundException: No account has that identity.
            ValidationException: The account or credentials are unavailable.
        """
        gateway = await self.gateways.get_by_id(gateway_id)
        CredentialValidator.gateway(gateway, kind)
        config = await self.configs.find(kind)
        key = self.codec.open(config.config) if config is not None else None
        api_key = CredentialValidator.key(key)
        return api_key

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
        gateway = await self.gateways.find_by_id(gateway_id)
        secret = None
        if gateway is not None and gateway.kind is kind:
            config = await self.configs.find(kind)
            if config is not None:
                secret = self.codec.open_webhook(config.config)
        return secret
