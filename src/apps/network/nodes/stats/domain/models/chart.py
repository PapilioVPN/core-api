"""Chart values, display resolution and full-range coverage."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from ..enums.period import Period


@dataclass(frozen=True, slots=True)
class Window:
    type: Period
    start: datetime
    end: datetime
    interval_seconds: int


@dataclass(frozen=True, slots=True)
class Measure:
    average: float | None
    peak: int | float | None
    sample_count: int


@dataclass(frozen=True, slots=True)
class Metrics:
    cpu_percent: Measure
    memory_percent: Measure
    disk_percent: Measure
    rx_bytes_per_second: Measure
    tx_bytes_per_second: Measure


@dataclass(frozen=True, slots=True)
class Point:
    timestamp: datetime
    coverage: Literal["complete", "partial", "missing"]
    sample_count: int
    expected_sample_count: int
    metrics: Metrics


@dataclass(frozen=True, slots=True)
class Chart:
    window: Window
    points: tuple[Point, ...]
    first_sample_at: datetime | None
    last_sample_at: datetime | None
    is_last_bucket_closed: bool | None
    summary: Metrics
