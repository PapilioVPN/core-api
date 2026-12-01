"""Supported node history periods."""

from enum import StrEnum


class Period(StrEnum):
    DAY = "24h"
    WEEK = "7d"
