"""Accept a stable request identity for one Xray operation."""

from uuid import UUID

from papilio.schemas.inputs import BaseDTO


class OperationRequest(BaseDTO):
    request_key: UUID
