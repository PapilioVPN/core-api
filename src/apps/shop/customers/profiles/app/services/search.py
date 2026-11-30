"""Apply panel search inputs to current customer records."""

from papilio.schemas.results import PagedType

from src.apps.shop.customers.profiles.app.interfaces.repositories import (
    ICustomerRepository,
)
from src.apps.shop.customers.profiles.domain.models.db import CustomerModel

from ...domain.dtos.search import ProfileSearch


class ProfileSearchService:
    def __init__(self, repo: ICustomerRepository) -> None:
        """Bind panel search to the current request.

        Args:
            repo: PostgreSQL customer repository.

        Returns:
            None.
        """
        self.repo = repo

    async def search(self, data: ProfileSearch) -> PagedType[CustomerModel]:
        """Read a filtered page from current customer state.

        Args:
            data: Validated text, group, block state and paging inputs.

        Returns:
            The page and matching total.
        """
        page = await self.repo.search(
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
            q=data.q,
            group_id=data.group_id,
            is_blocked=data.is_blocked,
        )
        return page
