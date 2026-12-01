"""Decode signed provider JSON with JavaScript number spelling."""

from decimal import Decimal
from json import loads
from math import isfinite

import orjson
from pydantic import TypeAdapter

_OBJECT = TypeAdapter(dict[str, object])


class SignedJSON:
    @staticmethod
    def load(body: bytes) -> dict[str, object]:
        """Read a signed object and preserve its original member order."""
        payload = loads(
            body,
            parse_float=SignedJSON._number,
            parse_constant=SignedJSON._number,
        )
        data = _OBJECT.validate_python(payload, strict=True)
        return data

    @staticmethod
    def _number(raw: str) -> orjson.Fragment:
        """Apply the JavaScript spelling for integral and small decimals."""
        value = float(raw)
        if not isfinite(value):
            raise ValueError("Nonfinite JSON number")
        encoded = orjson.dumps(value).removesuffix(b".0")
        if value == 0:
            encoded = b"0"
        elif b"e" in encoded and 1e-6 <= abs(value) < 1e21:
            encoded = format(Decimal(encoded.decode()), "f").encode()
        return orjson.Fragment(encoded)
