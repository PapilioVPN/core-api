"""Audit history page and options over matching search text."""

from dataclasses import dataclass
from datetime import datetime

from papilio.schemas.results import PagedType

from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.models.db import AuditModel


@dataclass(frozen=True, slots=True)
class AuditOptions:
    actors: dict[int, int]
    actions: dict[AuditAction, int]
    first: datetime | None
    last: datetime | None


@dataclass(frozen=True, slots=True)
class AuditSearchResult:
    page: PagedType[AuditModel]
    options: AuditOptions
