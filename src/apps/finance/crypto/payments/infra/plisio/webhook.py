"""Authenticate ordered JSON callbacks from Plisio."""

from decimal import Decimal
from hmac import compare_digest, digest
from json import loads

import orjson
from papilio.errors.exceptions import (
    UnAuthorizedException,
    ValidationException,
)
from pydantic import SecretStr, TypeAdapter

from ...domain.dtos.confirm import InvoiceConfirmation
from ..signed_json import SignedJSON
from .results import CompletedNotice, Notice

_SIGNATURE = TypeAdapter(str)


class PlisioWebhookCodec:
    def read(
        self, gateway_id: int, body: bytes, key: SecretStr | None
    ) -> InvoiceConfirmation | None:
        """Verify the callback and read its completed invoice evidence.

        Args:
            gateway_id: Provider account addressed by the callback.
            body: Bounded raw JSON body.
            key: API key of the addressed Plisio account.

        Returns:
            Authenticated invoice evidence or None for another status.

        Raises:
            UnAuthorizedException: Account or signature verification fails.
            ValidationException: The signed payload is malformed.
        """
        signed = self._authenticate(body, key)
        confirmation = None
        try:
            payload = loads(signed, parse_float=Decimal)
            notice = Notice.model_validate(payload)
            if notice.ipn_type == "invoice" and notice.status == "completed":
                completed = CompletedNotice.model_validate(payload)
                confirmation = InvoiceConfirmation(
                    gateway_id,
                    completed.switch_id or completed.txn_id,
                    completed.txn_id,
                    completed.source_amount,
                    completed.source_currency,
                )
        except ValueError:
            raise ValidationException(
                message="Invalid Plisio notification.",
                message_code="plisio_webhook_invalid",
                loc=["body"],
            ) from None
        return confirmation

    @staticmethod
    def _authenticate(body: bytes, key: SecretStr | None) -> bytes:
        canonical = None
        valid = False
        if key is not None:
            try:
                payload = SignedJSON.load(body)
                signature = _SIGNATURE.validate_python(
                    payload.pop("verify_hash", None), strict=True
                )
                canonical = orjson.dumps(payload)
                secret = key.get_secret_value().encode()
                expected = digest(secret, canonical, "sha1").hex().encode()
                valid = compare_digest(expected, signature.encode())
            except (ValueError, TypeError, RecursionError):
                pass
        if not valid or canonical is None:
            raise UnAuthorizedException(
                message="Invalid Plisio notification signature.",
                message_code="plisio_webhook_signature_invalid",
            )
        return canonical
