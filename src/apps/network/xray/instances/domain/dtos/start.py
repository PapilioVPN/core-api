"""Request a start using the instance's local Node configuration."""

from uuid import UUID

from papilio.schemas.inputs import BaseDTO


class StartRequest(BaseDTO):
    request_key: UUID
