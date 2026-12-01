"""Connection observations shown to the administrator."""

from datetime import datetime

from papilio.schemas.outputs import BaseOutput
from pydantic import Field

from ...domain.enums.status import HealthStatus


class HealthOutput(BaseOutput):
    node_id: int = Field(validation_alias="id")
    status: HealthStatus
    last_checked_at: datetime | None
    last_seen_at: datetime | None
