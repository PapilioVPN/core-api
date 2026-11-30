"""Record an operator's transfer for an existing destination card."""

from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.finance.banking.payment_cards.app.interfaces.services import (
    IPaymentCardService,
)
from src.apps.finance.card_to_card.transfers.domain.dtos.transfers import (
    AdminTransferCreate,
)
from src.apps.finance.card_to_card.transfers.domain.enums.source import (
    TransferSource,
)
from src.apps.finance.card_to_card.transfers.domain.models.db import (
    TransferModel,
)
from src.apps.finance.card_to_card.transfers.domain.models.events import (
    TransferCreated,
)

from ...infra.broker.publishers import transfer_created
from ..interfaces.services import ITransferService


class AdminTransferService:
    def __init__(
        self,
        cards: IPaymentCardService,
        transfers: ITransferService,
        outbox: OutboxWriter,
    ) -> None:
        self.cards = cards
        self.transfers = transfers
        self.outbox = outbox

    @transactional
    async def create(
        self, data: AdminTransferCreate, *, admin_id: int
    ) -> TransferModel:
        """Resolve the selected card and store the operator entry.

        Args:
            data: Amount, destination card ID and optional bank timestamp.
            admin_id: Authenticated administrator identity.

        Returns:
            The stored transfer with a publication recorded for relay.

        Raises:
            NotFoundException: The selected card does not exist.
        """
        card = await self.cards.get_by_id(data.card_id)
        transfer = await self.transfers.create(
            TransferModel(
                amount=data.amount,
                card_id=card.id,
                transferred_at=data.transferred_at,
                created_at=utc_now(),
                source=TransferSource.ADMIN,
                source_id=admin_id,
            )
        )
        await self.outbox.append(
            transfer_created, TransferCreated(transfer_id=transfer.id)
        )
        return transfer
