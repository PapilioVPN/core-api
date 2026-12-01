"""Native scheduler identities and their intervals in seconds."""

from ...domain.dtos.collect import CollectPolicy


class BrokerConfig:
    collect_task = "network.nodes.stats.collect.v1"
    collect_schedule = [
        {
            "schedule_id": "node-stats-collect",
            "interval": 60,
            "kwargs": {"policy": CollectPolicy().model_dump(mode="json")},
        }
    ]
    prune_task = "network.nodes.stats.prune.v1"
    prune_schedule = [{"schedule_id": "node-stats-prune", "interval": 3600}]
