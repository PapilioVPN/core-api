"""Public chart points and metadata for the admin panel."""

from datetime import datetime
from typing import Literal, Self

from papilio.schemas.outputs import BaseOutput
from pydantic import Field

from ...domain.enums.period import Period
from ...domain.models.chart import Chart, Metrics


class PointOutput(BaseOutput):
    timestamp: datetime
    coverage: Literal["complete", "partial", "missing"]
    sample_count: int
    expected_sample_count: int
    metrics: Metrics


class ChartMeta(BaseOutput):
    type: Period
    start: datetime = Field(serialization_alias="from")
    to: datetime
    interval_seconds: int
    point_count: int
    first_sample_at: datetime | None
    last_sample_at: datetime | None
    is_last_bucket_closed: bool | None
    summary: Metrics

    @classmethod
    def from_chart(cls, chart: Chart) -> Self:
        """Expose metadata for the entire query window."""
        window = chart.window
        return cls(
            type=window.type,
            start=window.start,
            to=window.end,
            interval_seconds=window.interval_seconds,
            point_count=len(chart.points),
            first_sample_at=chart.first_sample_at,
            last_sample_at=chart.last_sample_at,
            is_last_bucket_closed=chart.is_last_bucket_closed,
            summary=chart.summary,
        )
