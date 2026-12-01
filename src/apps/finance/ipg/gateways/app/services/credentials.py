"""Read authoritative credentials for issuing a payment."""

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.gateways.domain.models.configs import Merchant

from ..interfaces.configs import IConfigService, IGatewayConfigCodec


class GatewayConfigService:
    def __init__(
        self,
        configs: IConfigService,
        codec: IGatewayConfigCodec,
    ) -> None:
        self.configs = configs
        self.codec = codec

    async def merchant(self, kind: GatewayKind) -> Merchant | None:
        """Read the merchant credential of an active gateway.

        Args:
            kind: Provider kind selected by the caller.

        Returns:
            The gateway identity and merchant credential, if available.
        """
        config = await self.configs.find_by_kind(kind, is_active=True)
        merchant = None
        if config is not None:
            token = config.config.get("merchant_id")
            credential = self.codec.open(config.config)
            if credential is not None and token is not None:
                merchant = Merchant(
                    gateway_id=config.gateway_id,
                    id=credential,
                    token=str(token),
                )
        return merchant
