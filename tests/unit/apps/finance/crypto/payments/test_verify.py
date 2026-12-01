"""Bind each scheduled invoice to its own account credentials."""

from unittest.mock import AsyncMock, call

import pytest
from dishka import Provider, Scope, make_async_container
from pydantic import SecretStr

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IGatewayCredentialService,
)
from src.apps.finance.crypto.payments.app.interfaces.repositories import (
    IVerifyRepository,
)
from src.apps.finance.crypto.payments.app.pipelines.verify import (
    VerifyPipeline,
)
from src.apps.finance.crypto.payments.domain.dtos.verify import VerifyWork
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceStatusRequest,
    InvoiceStatusResult,
)
from src.apps.finance.crypto.payments.domain.models.verify import VerifyTarget

pytestmark = pytest.mark.unit


async def test_plisio_checks_each_invoice_with_its_own_key() -> None:
    targets = (
        VerifyTarget(1, 21, "missing-key"),
        VerifyTarget(2, 22, "second"),
        VerifyTarget(3, 23, "third"),
        VerifyTarget(4, 22, "same-gateway"),
    )
    second_key = SecretStr("second-key")
    third_key = SecretStr("third-key")
    repo = AsyncMock()
    repo.selected.return_value = targets
    credentials = AsyncMock()
    credentials.api_key.return_value = None
    credentials.api_keys.return_value = {22: second_key, 23: third_key}
    client = AsyncMock()
    client.check.return_value = InvoiceStatusResult(PaymentStatus.PENDING)

    provider = Provider(scope=Scope.REQUEST)
    provider.provide(lambda: repo, provides=IVerifyRepository)
    provider.provide(lambda: credentials, provides=IGatewayCredentialService)
    container = make_async_container(provider)
    try:
        pipeline = VerifyPipeline(container, client)
        result = await pipeline.run(
            VerifyWork(ids=[item.id for item in targets])
        )
    finally:
        await container.close()

    credentials.api_keys.assert_awaited_once_with({21, 22, 23})
    assert client.check.await_args_list == [
        call(InvoiceStatusRequest(2, 22, "second", second_key)),
        call(InvoiceStatusRequest(3, 23, "third", third_key)),
        call(InvoiceStatusRequest(4, 22, "same-gateway", second_key)),
    ]
    assert [(item.id, item.result.status) for item in result.checked] == [
        (1, PaymentStatus.UNKNOWN),
        (2, PaymentStatus.PENDING),
        (3, PaymentStatus.PENDING),
        (4, PaymentStatus.PENDING),
    ]
