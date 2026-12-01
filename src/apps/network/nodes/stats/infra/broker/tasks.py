"""Declare the host history jobs using typed native references."""

from collections.abc import Sequence

from papilio_tasks.apps.schedulers import Task

from ...domain.dtos.collect import CollectPolicy
from ...domain.models.db import StatModel
from .config import BrokerConfig

collect_stats = Task[[CollectPolicy], Sequence[StatModel]](
    name=BrokerConfig.collect_task
)
prune_stats = Task[[], tuple[int, ...]](name=BrokerConfig.prune_task)
