"""Verify signed NOWPayments notifications at the provider boundary."""

from decimal import Decimal
from hmac import digest

import pytest
from papilio.errors.exceptions import UnAuthorizedException
from pydantic import SecretStr

from src.apps.finance.crypto.payments.infra.nowpayments.webhook import (
    NowPaymentsWebhookCodec,
)

pytestmark = pytest.mark.unit

_SECRET = SecretStr("fixture-notification-key")
_BODY = (
    '{"price_currency":"usd","payment_status":"finished","invoice_id":"321",'
    '"price_amount":0.00000001,"payment_id":456,"pay_amount":1,"actually_paid":1,'
    '"fee":{"label":"پرداخت","amount":2.0}}'
).encode()
_CANONICAL = (
    '{"actually_paid":1,"fee":{"amount":2,"label":"پرداخت"},"invoice_id":"321",'
    '"pay_amount":1,"payment_id":456,"payment_status":"finished","price_amount":1e-8,'
    '"price_currency":"usd"}'
).encode()


def test_read_finished_notification() -> None:
    signature = digest(
        _SECRET.get_secret_value().encode(), _CANONICAL, "sha512"
    ).hex()
    observation = NowPaymentsWebhookCodec().read(12, _BODY, signature, _SECRET)

    assert observation is not None
    assert observation.actually_paid == observation.pay_amount == Decimal(1)
    result = observation.evidence
    assert result is not None
    assert (result.gateway_id, result.invoice_ref, result.payment_ref) == (
        12,
        "321",
        "456",
    )
    assert result.quote_amount == Decimal("0.00000001")
    assert result.quote_currency == "usd"


def test_reject_modified_signed_amount() -> None:
    signature = digest(
        _SECRET.get_secret_value().encode(), _CANONICAL, "sha512"
    ).hex()
    changed = _BODY.replace(b"0.00000001", b"0.00000002")
    with pytest.raises(UnAuthorizedException):
        NowPaymentsWebhookCodec().read(12, changed, signature, _SECRET)
