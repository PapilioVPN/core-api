"""Validate management connection values without contacting the node."""

import re
from ipaddress import ip_address

from cryptography.x509 import load_pem_x509_certificates
from pydantic import SecretStr

LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)


class NodeValidator:
    @staticmethod
    def address(value: str) -> str:
        """Accept a DNS name or unbracketed IPv4 or IPv6 literal."""
        try:
            if "%" in value:
                raise ValueError
            address = str(ip_address(value))
        except ValueError:
            address = value.removesuffix(".").lower()
            labels = address.split(".")
            if (
                len(address) > 253
                or not value.isascii()
                or labels[-1].isdigit()
                or not all(LABEL.fullmatch(label) for label in labels)
            ):
                raise ValueError(
                    "Enter a DNS name or IP address without a scheme or port."
                ) from None
        return address

    @staticmethod
    def api_key(value: SecretStr) -> SecretStr:
        """Accept visible ASCII metadata in the Node API key."""
        key = value.get_secret_value()
        if not 1 <= len(key) <= 4096 or any(
            not 33 <= ord(char) <= 126 for char in key
        ):
            raise ValueError(
                "Enter a Node API key using visible ASCII characters."
            )
        return value

    @staticmethod
    def ca_pem(value: str) -> str:
        """Accept a PEM certificate bundle without private keys."""
        try:
            if "PRIVATE KEY-----" in value or not load_pem_x509_certificates(
                value.encode("ascii")
            ):
                raise ValueError
        except ValueError:
            raise ValueError(
                "Enter a PEM-encoded Node CA certificate or bundle."
            ) from None
        return value
