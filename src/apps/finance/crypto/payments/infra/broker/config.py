"""Broker identities for crypto payment checks and outcomes."""

from faststream.nats import JStream


class BrokerConfig:
    verify_task = "finance.crypto.plisio.verify_payments.v1"
    check_task = "finance.crypto.plisio.check_payments.v1"
    verify_schedule = [
        {
            "schedule_id": "plisio-payment-verification",
            "interval": 60,
            "kwargs": {
                "policy": {
                    "limit": 100,
                    "workers": 4,
                    "window_minutes": 1440,
                    "cooldown_seconds": 60,
                },
            },
        },
    ]
    confirmed = "papiliovpn.finance.crypto.payment.confirmed.v1"
    verification_requested = (
        "papiliovpn.finance.crypto.payment.verification_requested.v1"
    )
    verification_durable = "papiliovpn-finance-crypto-nowpayments-verify"
    stream = JStream(
        "papiliovpn_finance_crypto_payments",
        subjects=[confirmed, verification_requested],
    )
