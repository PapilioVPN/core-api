"""Events published for committed Xray operations."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType


class StartRequested(BaseDTO):
    operation_id: IdType
