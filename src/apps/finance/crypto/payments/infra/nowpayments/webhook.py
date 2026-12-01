"""Authenticate NOWPayments IPNs and normalize their finished invoices."""

from decimal import Decimal
from hmac import compare_digest, digest
from json import loads

import orjson
from papilio.errors.exceptions import (
    UnAuthorizedException,
    ValidationException,
)
from pydantic import SecretStr

from ...domain.dtos.confirm import InvoiceConfirmation
from ..signed_json import SignedJSON
from .results import FinishedNotice, Notice


class NowPaymentsWebhookCodec:
    def read(
        self,
        gateway_id: int,
        body: bytes,
        signature: str | None,
        secret: SecretStr | None,
    ) -> InvoiceConfirmation | None:
        """Verify the provider signature and read the signed invoice terms.

        Args:
            gateway_id: Account addressed by the callback.
            body: Bounded raw webhook body.
            signature: The x-nowpayments-sig header.
            secret: Signing secret of the addressed account.

        Returns:
            Authenticated finished invoice evidence, or None for other updates.

        Raises:
            UnAuthorizedException: The account or signature cannot be verified.
            ValidationException: The signed payload is malformed.
        """
        canonical = self._canonical(body)
        valid = False
        if (
            canonical is not None
            and signature is not None
            and secret is not None
        ):
            key = secret.get_secret_value().encode()
            expected = digest(key, canonical, "sha512").hex().encode()
            valid = compare_digest(expected, signature.encode())
        if not valid or canonical is None:
            raise UnAuthorizedException(
                message="Invalid NOWPayments notification signature.",
                message_code="nowpayments_webhook_signature_invalid",
            )

        confirmation = None
        try:
            payload = loads(canonical, parse_float=Decimal)
            notice = Notice.model_validate(payload)
            if (
                notice.payment_status == "finished"
                and notice.invoice_id is not None
            ):
                finished = FinishedNotice.model_validate(payload)
                confirmation = InvoiceConfirmation(
                    gateway_id,
                    finished.invoice_id,
                    finished.payment_id,
                    finished.price_amount,
                    finished.price_currency,
                )
        except ValueError:
            raise ValidationException(
                message="Invalid NOWPayments notification.",
                message_code="nowpayments_webhook_invalid",
                loc=["body"],
            ) from None
        return confirmation

    @staticmethod
    def _canonical(body: bytes) -> bytes | None:
        """Sort keys and encode values using the provider's JSON form."""
        canonical = None
        try:
            payload = SignedJSON.load(body)
            canonical = orjson.dumps(payload, option=orjson.OPT_SORT_KEYS)
        except (ValueError, TypeError, RecursionError):
            pass
        return canonical
