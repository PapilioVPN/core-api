"""Dependency health observations."""

from typing import Protocol

from src.apps.core.system.health.domain.models.pg import PostgresServerTime


class IPostgresProbe(Protocol):
    async def ping(self) -> bool: ...

    async def read_server_time(self) -> PostgresServerTime | None: ...


class IRedisProbe(Protocol):
    async def ping(self) -> bool: ...
