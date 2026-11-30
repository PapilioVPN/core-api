"""Catalog sort fields."""

from papilio.types.enums import FaStrEnum


class CatalogSort(FaStrEnum):
    PRIORITY = ("priority", "اولویت")
    TITLE = ("title", "عنوان")
    PRICE = ("price", "قیمت")
    CREATED_AT = ("created_at", "زمان ثبت")
