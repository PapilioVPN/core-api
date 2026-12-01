"""Typed periodic node health work."""

from papilio_tasks.apps.schedulers import Task

from ...domain.dtos.refresh import RefreshPolicy
from ...domain.models.check import HealthRefresh
from .config import BrokerConfig

refresh_health = Task[[RefreshPolicy], HealthRefresh](
    name=BrokerConfig.refresh_task
)
