"""JetStream identities for managed Xray instances."""

from faststream.nats import JStream


class BrokerConfig:
    start_requested = "papiliovpn.network.xray.start_requested.v1"
    start_durable = "papiliovpn-network-xray-start"
    stop_requested = "papiliovpn.network.xray.stop_requested.v1"
    stop_durable = "papiliovpn-network-xray-stop"
    stream = JStream(
        "papiliovpn_network_xray", subjects=[start_requested, stop_requested]
    )
