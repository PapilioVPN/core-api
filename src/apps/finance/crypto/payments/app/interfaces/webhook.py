"""NOWPayments notification interfaces."""

from typing import Protocol

from pydantic import SecretStr

from ...domain.dtos.confirm import InvoiceConfirmation


class INowPaymentsWebhookCodec(Protocol):
    def read(
        self,
        gateway_id: int,
        body: bytes,
        signature: str | None,
        secret: SecretStr | None,
    ) -> InvoiceConfirmation | None: ...


class INowPaymentsWebhookService(Protocol):
    async def read(
        self, gateway_id: int, body: bytes, signature: str | None
    ) -> InvoiceConfirmation | None: ...
