"""Store nodes and read the operator's registry in display order."""

from collections.abc import Mapping, Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.schemas.results import PagedType
from papilio.types.constants import INT64_MAX
from sqlalchemy import case, func, or_, select
from sqlmodel import col

from ....domain.dtos.search import NodeSearch
from ....domain.models.db import NodeModel
from ..tables import NodeTable


class NodeRepository(PGPersistenceRepository[NodeModel]):
    table = NodeTable

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> NodeModel | None:
        """Clear old credentials and observations when the endpoint moves."""
        table = NodeTable
        endpoint = {"address": col(table.address), "port": col(table.port)}
        credentials = {
            "api_key_ciphertext": col(table.api_key_ciphertext),
            "ca_pem": col(table.ca_pem),
        }
        connection = {
            **endpoint,
            **credentials,
            "is_enabled": col(table.is_enabled),
            "default_timeout": col(table.default_timeout),
        }
        updates = dict(changes)
        moved = [
            column.is_distinct_from(changes[field])
            for field, column in endpoint.items()
            if field in changes
        ]
        if moved:
            changed_endpoint = or_(*moved)
            for field, column in credentials.items():
                if field not in changes:
                    updates[field] = case(
                        (changed_endpoint, None), else_=column
                    )
        differences = [
            column.is_distinct_from(changes[field])
            for field, column in connection.items()
            if field in changes
        ]
        if differences:
            changed = or_(*differences)
            revision = col(table.connection_revision)
            updates.update(
                connection_revision=case(
                    (changed, revision + 1), else_=revision
                ),
                connection_status=case(
                    (changed, "unchecked"), else_=col(table.connection_status)
                ),
                probe_started_at=case(
                    (changed, None), else_=col(table.probe_started_at)
                ),
                last_checked_at=case(
                    (changed, None), else_=col(table.last_checked_at)
                ),
                last_seen_at=case(
                    (changed, None), else_=col(table.last_seen_at)
                ),
            )
        node = await super().update_by_id(id, updates)
        return node

    async def search(self, data: NodeSearch) -> PagedType[NodeModel]:
        """Match literal name and address substrings and enabled states."""
        table = self.table
        where = []
        if data.q is not None:
            where.append(
                or_(
                    col(table.name).icontains(data.q, autoescape=True),
                    col(table.address).icontains(data.q, autoescape=True),
                )
            )
        if data.is_enabled:
            where.append(col(table.is_enabled).in_(data.is_enabled))
        id = col(table.id)
        page = await self.get_page(
            where=where,
            order_by=[
                func.coalesce(col(table.sort_order), -id).asc(),
                id.asc(),
            ],
            limit=data.per_page,
            offset=min((data.page - 1) * data.per_page, INT64_MAX),
        )
        return page

    async def set_order(
        self, positions: Mapping[int, int | None]
    ) -> Sequence[NodeModel]:
        """Set the selected priorities in one native PostgreSQL update.

        Args:
            positions: An explicit priority or a default per registry ID.

        Returns:
            The updated records for the identities in the database.
        """
        columns = NodeTable.__table__.c
        nodes = await self.bulk_update(
            [
                {"id": id, "sort_order": value}
                for id, value in positions.items()
            ],
            key_columns=[columns.id],
            update_columns=[columns.sort_order],
        )
        return nodes

    async def count_states(self) -> dict[bool, int]:
        """Count existing states independently of the current search."""
        state = col(self.table.is_enabled)
        result = await self.uow.execute(
            select(state, func.count()).group_by(state)
        )
        return {enabled: count for enabled, count in result.tuples()}
