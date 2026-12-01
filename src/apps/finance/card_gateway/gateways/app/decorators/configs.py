"""Forget the changed record after a successful config replacement."""

from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from src.apps.finance.card_gateway.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)

from ..interfaces.cache import ICacheOwner


class forget_cache:
    @staticmethod
    def one[Owner: ICacheOwner, **P](
        operation: Callable[
            Concatenate[Owner, GatewayModel, P], Awaitable[ConfigModel]
        ],
    ) -> Callable[
        Concatenate[Owner, GatewayModel, P], Coroutine[Any, Any, ConfigModel]
    ]:
        @wraps(operation)
        async def wrapped(
            self: Owner,
            gateway: GatewayModel,
            *args: P.args,
            **kwargs: P.kwargs,
        ) -> ConfigModel:
            config = await operation(self, gateway, *args, **kwargs)
            await self.cache.forget(gateway.kind)
            return config

        return wrapped
