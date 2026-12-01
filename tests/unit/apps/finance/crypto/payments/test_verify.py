"""Use the unique Plisio account for a scheduled group."""

from unittest.mock import AsyncMock, call

import pytest
from dishka import Provider, Scope, make_async_container
from pydantic import SecretStr

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IGatewayCredentialService,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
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


@pytest.mark.parametrize("configured", [True, False])
async def test_plisio_checks_with_one_provider_key(configured: bool) -> None:
    targets = (
        VerifyTarget(1, 21, "first"),
        VerifyTarget(2, 21, "second"),
    )
    key = SecretStr("provider-key")
    repo = AsyncMock()
    repo.selected.return_value = targets
    credentials = AsyncMock(spec=IGatewayCredentialService)
    credentials.api_key_by_kind.return_value = key if configured else None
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

    credentials.api_key_by_kind.assert_awaited_once_with(GatewayKind.PLISIO)
    if configured:
        assert client.check.await_args_list == [
            call(InvoiceStatusRequest(1, 21, "first", key)),
            call(InvoiceStatusRequest(2, 21, "second", key)),
        ]
    else:
        client.check.assert_not_awaited()
    status = PaymentStatus.PENDING if configured else PaymentStatus.UNKNOWN
    assert [(item.id, item.result.status) for item in result.checked] == [
        (1, status),
        (2, status),
    ]
