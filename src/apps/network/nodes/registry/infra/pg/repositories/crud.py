"""Store nodes and read the operator's registry in display order."""

from collections.abc import Mapping, Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.schemas.results import PagedType
from papilio.types.constants import INT64_MAX
from sqlalchemy import (
    BigInteger,
    ColumnElement,
    Update,
    and_,
    case,
    cast,
    func,
    or_,
    select,
    update,
)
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
        node = await self._update_active_by_id(id, updates)
        return node

    async def archive_by_id(self, id: int) -> NodeModel | None:
        """Archive an active node and retain its identity and history."""
        node = await self._update_active_by_id(id, self._archive_values())
        return node

    async def archive_by_ids(self, ids: Sequence[int]) -> Sequence[NodeModel]:
        """Archive the matching active nodes together in one statement."""
        table = self.table
        nodes = await self.update(
            and_(col(table.id).in_(ids), col(table.archived_at).is_(None)),
            self._archive_values(),
        )
        return nodes

    async def _update_active_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> NodeModel | None:
        table = self.table
        stmt: Update = (
            update(table)
            .where(col(table.id) == id, col(table.archived_at).is_(None))
            .values(**changes)
            .returning(table)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    def _archive_values() -> Mapping[str, object]:
        return {"archived_at": func.statement_timestamp(), "is_enabled": False}

    async def search(self, data: NodeSearch) -> PagedType[NodeModel]:
        """Match literal name and address substrings and enabled states."""
        table = self.table
        where: list[ColumnElement[bool]] = [col(table.archived_at).is_(None)]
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
        table = self.table
        id = col(table.id)
        nodes = await self.update(
            and_(id.in_(positions), col(table.archived_at).is_(None)),
            {"sort_order": cast(case(dict(positions), value=id), BigInteger)},
        )
        return nodes

    async def count_states(self) -> dict[bool, int]:
        """Count existing states independently of the current search."""
        table = self.table
        state = col(table.is_enabled)
        stmt = (
            select(state, func.count())
            .where(col(table.archived_at).is_(None))
            .group_by(state)
        )
        result = await self.uow.execute(stmt)
        return {enabled: count for enabled, count in result.tuples()}
