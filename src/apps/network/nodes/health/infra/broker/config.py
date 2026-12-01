"""Broker identity and interval for periodic node health."""

from ...domain.dtos.refresh import RefreshPolicy


class BrokerConfig:
    refresh_task = "network.nodes.health.refresh.v1"
    refresh_policy = RefreshPolicy()
    refresh_schedule = [
        {
            "schedule_id": "node-health-refresh",
            "interval": refresh_policy.cooldown_seconds,
            "kwargs": {"policy": refresh_policy.model_dump(mode="json")},
        }
    ]
