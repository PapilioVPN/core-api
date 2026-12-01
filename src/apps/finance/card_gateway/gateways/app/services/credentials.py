"""Read authoritative Variza credentials for provider operations."""

from pydantic import SecretStr

from ...domain.dtos.configs import VarizaLinkConfig
from ..interfaces.configs import IConfigService, IGatewayConfigCodec


class GatewayConfigService:
    def __init__(
        self,
        configs: IConfigService,
        codec: IGatewayConfigCodec,
    ) -> None:
        self.configs = configs
        self.codec = codec

    async def link(self, id: int) -> VarizaLinkConfig | None:
        """Read usable link settings for the specified active account."""
        record = await self.configs.find_active(id)
        config = (
            self.codec.open_link(record.config) if record is not None else None
        )
        return config

    async def webhook(self, id: int) -> SecretStr | None:
        """Read the current signing secret for an existing account."""
        record = await self.configs.find(id)
        secret = (
            self.codec.open_webhook(record.config)
            if record is not None
            else None
        )
        return secret
