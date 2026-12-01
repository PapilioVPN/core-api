"""Broker identity for committed crypto payment outcomes."""

from faststream.nats import JStream


class BrokerConfig:
    confirmed = "papiliovpn.finance.crypto.payment.confirmed.v1"
    stream = JStream(
        "papiliovpn_finance_crypto_payments", subjects=[confirmed]
    )
