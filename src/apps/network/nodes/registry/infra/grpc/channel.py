"""Open a TLS gRPC channel for the registered management endpoint."""

from grpc import ssl_channel_credentials
from grpc.aio import Channel
from py_bridge.api.grpc.client import create_channel

from ...app.interfaces.credentials import INodeKeyCipher

MAX_RPC_SECONDS = 30


class NodeChannel:
    def __init__(self, cipher: INodeKeyCipher) -> None:
        self.cipher = cipher

    async def open(
        self,
        *,
        address: str,
        port: int,
        ciphertext: str | None,
        ca_pem: str | None,
    ) -> Channel | None:
        """Return a channel owned by the caller when a usable key exists."""
        key = await self.cipher.open(ciphertext)
        if key is None:
            return None

        host = f"[{address}]" if ":" in address else address
        credentials = ssl_channel_credentials(
            root_certificates=ca_pem.encode() if ca_pem else None
        )
        return create_channel(
            f"{host}:{port}",
            api_key=key.get_secret_value(),
            credentials=credentials,
        )
