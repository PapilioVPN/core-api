"""PostgreSQL storage for retailer payment destination cards."""

from papilio.infra.db.table import BaseTable

from src.apps.finance.banking.payment_cards.domain.models.db import (
    PaymentCardModel,
)


class PaymentCardTable(PaymentCardModel, BaseTable, table=True):
    pass
