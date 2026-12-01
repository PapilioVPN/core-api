"""Align chart periods and summarize observed values without filling gaps."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from itertools import groupby
from math import ceil
from typing import Literal

from ...domain.dtos.collect import SAMPLE_SECONDS
from ...domain.enums.period import Period
from ...domain.models.chart import Chart, Measure, Metrics, Point, Window
from ...domain.models.db import StatModel

PERIODS = {
    Period.DAY: (timedelta(days=1), SAMPLE_SECONDS),
    Period.WEEK: (timedelta(days=7), 3600),
}


class ChartBuilder:
    @staticmethod
    def bucket(at: datetime, seconds: int) -> datetime:
        """Align an instant to a UTC interval boundary."""
        return datetime.fromtimestamp(
            int(at.timestamp()) // seconds * seconds, UTC
        )

    @classmethod
    def window(cls, period: Period, now: datetime) -> Window:
        """Derive the aligned lower bound and current exclusive upper bound."""
        span, seconds = PERIODS[period]
        return Window(period, cls.bucket(now - span, seconds), now, seconds)

    @staticmethod
    def percent(used: Decimal | None, total: Decimal | None) -> float | None:
        """Use only capacity reported in the same sample."""
        return (
            float(100 * used / total) if used is not None and total else None
        )

    @staticmethod
    def measure(values: Sequence[int | float | None]) -> Measure:
        """Summarize present samples, retaining observed zeros."""
        present = [value for value in values if value is not None]
        count = len(present)
        return Measure(
            sum(present) / count if count else None,
            max(present) if count else None,
            count,
        )

    @classmethod
    def metrics(cls, rows: Sequence[StatModel]) -> Metrics:
        """Compute each metric from its own samples."""
        return Metrics(
            cpu_percent=cls.measure([row.cpu_percent for row in rows]),
            memory_percent=cls.measure(
                [
                    cls.percent(row.memory_used_bytes, row.memory_total_bytes)
                    for row in rows
                ]
            ),
            disk_percent=cls.measure(
                [
                    cls.percent(row.disk_used_bytes, row.disk_total_bytes)
                    for row in rows
                ]
            ),
            rx_bytes_per_second=cls.measure(
                [
                    int(rate)
                    if (rate := row.rx_bytes_per_second) is not None
                    else None
                    for row in rows
                ]
            ),
            tx_bytes_per_second=cls.measure(
                [
                    int(rate)
                    if (rate := row.tx_bytes_per_second) is not None
                    else None
                    for row in rows
                ]
            ),
        )

    @classmethod
    def point(
        cls, at: datetime, rows: Sequence[StatModel], window: Window
    ) -> Point:
        """Report populated and incomplete parts of one aligned bucket."""
        end = min(at + timedelta(seconds=window.interval_seconds), window.end)
        expected = ceil((end - at).total_seconds() / SAMPLE_SECONDS)
        metrics = cls.metrics(rows)
        counts = (
            metrics.cpu_percent.sample_count,
            metrics.memory_percent.sample_count,
            metrics.disk_percent.sample_count,
            metrics.rx_bytes_per_second.sample_count,
            metrics.tx_bytes_per_second.sample_count,
        )
        coverage: Literal["complete", "partial", "missing"] = "missing"
        if all(count == expected for count in counts):
            coverage = "complete"
        elif any(counts):
            coverage = "partial"
        return Point(
            at,
            coverage,
            sum(row.received_at is not None for row in rows),
            expected,
            metrics,
        )

    @classmethod
    def chart(cls, window: Window, rows: Sequence[StatModel]) -> Chart:
        """Build a bounded series and its summary from raw observations.

        Args:
            window: UTC display bounds and interval.
            rows: Base samples ordered by their collection slot.

        Returns:
            Rendered points and metadata for the full selected window.
        """
        groups = groupby(
            rows,
            key=lambda row: cls.bucket(row.bucket_at, window.interval_seconds),
        )
        points = tuple(
            cls.point(at, tuple(samples), window) for at, samples in groups
        )
        received = [at for row in rows if (at := row.received_at) is not None]
        return Chart(
            window=window,
            points=points,
            first_sample_at=min(received, default=None),
            last_sample_at=max(received, default=None),
            is_last_bucket_closed=(
                points[-1].timestamp
                + timedelta(seconds=window.interval_seconds)
                <= window.end
                if points
                else None
            ),
            summary=cls.metrics(rows),
        )
