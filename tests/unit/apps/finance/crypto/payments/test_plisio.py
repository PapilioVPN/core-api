"""Verify Plisio's ordered JSON callback signature."""

from decimal import Decimal
from hmac import digest

import pytest
from papilio.errors.exceptions import UnAuthorizedException
from pydantic import SecretStr

from src.apps.finance.crypto.payments.infra.plisio.webhook import (
    PlisioWebhookCodec,
)

pytestmark = pytest.mark.unit

_KEY = SecretStr("fixture-plisio-key")
_SIGNED = (
    b'{"txn_id":"paid","ipn_type":"invoice","status":"completed",'
    b'"switch_id":"original","source_amount":1e-8,"source_currency":"USD"}'
)
_DIGEST = (
    digest(_KEY.get_secret_value().encode(), _SIGNED, "sha1").hex().encode()
)
_BODY = _SIGNED.replace(b"1e-8", b"0.00000001")[:-1] + (
    b',"verify_hash":"' + _DIGEST + b'"}'
)


def test_switched_invoice_uses_original_reference() -> None:
    proof = PlisioWebhookCodec().read(12, _BODY, _KEY)

    assert proof is not None
    assert (proof.gateway_id, proof.invoice_ref, proof.payment_ref) == (
        12,
        "original",
        "paid",
    )
    assert proof.quote_amount == Decimal("0.00000001")
    assert proof.quote_currency == "USD"


def test_reordered_payload_fails_signature_validation() -> None:
    changed = _BODY.replace(
        b'"txn_id":"paid","ipn_type":"invoice"',
        b'"ipn_type":"invoice","txn_id":"paid"',
    )
    with pytest.raises(UnAuthorizedException):
        PlisioWebhookCodec().read(12, changed, _KEY)
