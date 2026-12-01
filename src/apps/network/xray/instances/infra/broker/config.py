"""JetStream identities for managed Xray instances."""

from faststream.nats import JStream


class BrokerConfig:
    start_requested = "papiliovpn.network.xray.start_requested.v1"
    start_durable = "papiliovpn-network-xray-start"
    stream = JStream("papiliovpn_network_xray", subjects=[start_requested])
