"""Read filter options for committed card payments."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.finance.banking.payment_cards.infra.pg.tables import (
    PaymentCardTable,
)
from src.apps.finance.card_to_card.payments.domain.enums.mode import (
    PaymentMode,
)
from src.apps.finance.card_to_card.payments.domain.enums.status import (
    PaymentStatus,
)
from src.apps.finance.card_to_card.payments.domain.models.search import (
    CardOption,
    PaymentOptions,
)

from ..tables import CardPaymentTable


class CardPaymentFilterReader(PGReader):
    async def get_options(self) -> PaymentOptions:
        """Count observed cards, statuses and modes before selections.

        Returns:
            Options derived from all payments visible to Finance readers.
        """
        payment = CardPaymentTable
        card = PaymentCardTable
        stmt = (
            select(col(card.id), col(card.holder_name), func.count())
            .select_from(payment)
            .join(card, col(card.id) == col(payment.card_id))
            .group_by(col(card.id), col(card.holder_name))
            .order_by(col(card.holder_name), col(card.id))
        )
        cards = await self.uow.execute(stmt)

        status, mode = col(payment.status), col(payment.mode)
        stmt = select(status, mode, func.count()).group_by(status, mode)
        counts = await self.uow.execute(stmt)
        statuses: dict[PaymentStatus, int] = {}
        modes: dict[PaymentMode, int] = {}
        for state, kind, count in counts.tuples():
            statuses[state] = statuses.get(state, 0) + count
            modes[kind] = modes.get(kind, 0) + count
        return PaymentOptions(
            cards=tuple(CardOption(*row) for row in cards.tuples()),
            statuses=statuses,
            modes=modes,
        )
