"""Terms and outcomes of bounded payment verification."""

from dataclasses import dataclass

from pydantic import SecretStr

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind


@dataclass(frozen=True, slots=True)
class CheckTarget:
    id: int
    kind: GatewayKind
    amount: int
    reference: str
    credential: str


@dataclass(frozen=True, slots=True)
class Verification:
    id: int
    amount: int
    reference: str
    merchant_id: SecretStr


@dataclass(frozen=True, slots=True)
class VerifyBatch[T]:
    selected: tuple[int, ...]
    confirmed: tuple[T, ...]


@dataclass(frozen=True, slots=True)
class BankConfirmation:
    id: int
    reference: str
    code: str
