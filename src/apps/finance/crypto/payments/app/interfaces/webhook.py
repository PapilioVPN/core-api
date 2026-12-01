"""Interfaces for authenticated provider notifications."""

from typing import Protocol

from pydantic import SecretStr

from ...domain.dtos.confirm import InvoiceConfirmation
from ...domain.models.nowpayments import StatusResult


class INowPaymentsWebhookCodec(Protocol):
    def read(
        self,
        gateway_id: int,
        body: bytes,
        signature: str | None,
        secret: SecretStr | None,
    ) -> StatusResult | None: ...


class INowPaymentsWebhookService(Protocol):
    async def read(
        self, gateway_id: int, body: bytes, signature: str | None
    ) -> InvoiceConfirmation | None: ...


class IPlisioWebhookCodec(Protocol):
    def read(
        self, gateway_id: int, body: bytes, key: SecretStr | None
    ) -> InvoiceConfirmation | None: ...


class IPlisioWebhookService(Protocol):
    async def read(
        self, gateway_id: int, body: bytes
    ) -> InvoiceConfirmation | None: ...
