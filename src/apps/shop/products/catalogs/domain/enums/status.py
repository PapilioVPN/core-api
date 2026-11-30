"""Catalog publication states."""

from papilio.types.enums import FaStrEnum


class CatalogStatus(FaStrEnum):
    DRAFT = ("draft", "پیش‌نویس")
    PUBLISHED = ("published", "منتشرشده")
    PAUSED = ("paused", "متوقف")
