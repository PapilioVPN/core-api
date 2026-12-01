"""Apply independent patches through the existing node write service."""

from asyncio import TaskGroup
from collections.abc import Sequence

from dishka import AsyncContainer
from papilio.errors.exceptions import (
    ConflictException,
    NotFoundException,
    ValidationException,
)
from papilio.infra.scopes import Inject, request_scoped
from papilio.schemas.results import BatchResultType

from ...domain.dtos.batch import NodePatch
from ...domain.models.batch import PatchResult
from ...domain.models.db import NodeModel
from ..services.crud import NodeWriteService


class NodeBatchPipeline:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    async def update(
        self, items: Sequence[NodePatch]
    ) -> BatchResultType[NodeModel, ValidationException]:
        """Update first occurrences with independent native transactions.

        Args:
            items: A bounded selection with validated node changes.

        Returns:
            Committed nodes and per-item errors in request order.

        Raises:
            ValidationException: Every item was rejected.
        """
        seen: set[int] = set()
        errors: dict[int, ValidationException] = {}
        async with TaskGroup() as group:
            pending = {}
            for index, item in enumerate(items):
                if item.id in seen:
                    errors[index] = ValidationException(
                        message="Specify each node once.",
                        message_code="duplicate_node",
                        loc=["items", index, "id"],
                        input=item.id,
                    )
                else:
                    seen.add(item.id)
                    pending[index] = group.create_task(
                        self._patch(index, item)
                    )

        nodes = []
        for index, task in pending.items():
            result = task.result()
            if result.node is not None:
                nodes.append(result.node)
            if result.error is not None:
                errors[index] = result.error
        failures = [errors[index] for index in sorted(errors)]
        if failures and not nodes:
            raise ValidationException.get_invalid_input(failures)
        return BatchResultType(
            items=nodes, errors=failures, item_ids={node.id for node in nodes}
        )

    @request_scoped
    async def _patch(
        self,
        index: int,
        item: NodePatch,
        *,
        writes: NodeWriteService = Inject(),
    ) -> PatchResult:
        try:
            node = await writes.update(item.id, item.changes)
        except NotFoundException as error:
            result = PatchResult(
                error=ValidationException(
                    message=error.message,
                    message_code=error.message_code,
                    loc=["items", index, "id"],
                    input=item.id,
                )
            )
        except ConflictException as error:
            result = PatchResult(
                error=ValidationException(
                    message=error.message,
                    message_code=error.message_code,
                    loc=["items", index, "changes"],
                )
            )
        except ValidationException as error:
            result = PatchResult(
                error=ValidationException(
                    message=error.message,
                    message_code=error.message_code,
                    loc=["items", index, "changes", *error.loc],
                )
            )
        else:
            result = PatchResult(node=node)
        return result
