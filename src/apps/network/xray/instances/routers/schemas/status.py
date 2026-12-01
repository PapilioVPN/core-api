"""Present Xray status and live-read failures to the administrator panel."""

from datetime import datetime
from http import HTTPStatus
from typing import Self

from papilio.api.responses.envelope import APIResponse
from papilio.errors.outputs import BaseErrorOut
from papilio.schemas.outputs import BaseOutput
from pydantic import Field

from ...domain.enums.status import InstanceState, ReadStatus
from ...domain.models.status import StatusResult

HTTP_ERRORS = {
    ReadStatus.NO_KEY: (
        HTTPStatus.BAD_REQUEST,
        "Configure a usable Node API key.",
    ),
    ReadStatus.NOT_FOUND: (
        HTTPStatus.NOT_FOUND,
        "Xray instance was not found.",
    ),
    ReadStatus.TIMEOUT: (HTTPStatus.GATEWAY_TIMEOUT, "Node did not respond."),
    ReadStatus.UNAVAILABLE: (
        HTTPStatus.SERVICE_UNAVAILABLE,
        "Xray status is unavailable.",
    ),
    ReadStatus.REJECTED: (
        HTTPStatus.BAD_GATEWAY,
        "Node rejected the request.",
    ),
    ReadStatus.UNSUPPORTED: (
        HTTPStatus.BAD_GATEWAY,
        "Node does not support Xray status.",
    ),
    ReadStatus.FAILED: (HTTPStatus.BAD_GATEWAY, "Xray status request failed."),
}


class StatusOutput(BaseOutput):
    node_id: int
    instance_id: str
    state: InstanceState
    received_at: datetime
    node_version: str | None
    xray_version: str | None
    keep_alive_expires_at: datetime | None
    applied_config_sha256: str | None


class StatusResponse(APIResponse[StatusOutput, None]):
    status_code: HTTPStatus = Field(default=HTTPStatus.OK, exclude=True)

    @classmethod
    def from_result(cls, result: StatusResult) -> Self:
        """Build the native response for an observation or request error."""
        if result.instance is not None:
            response = cls(
                success=True, data=StatusOutput.from_obj(result.instance)
            )
        else:
            status, message = HTTP_ERRORS[result.status]
            response = cls(
                success=False,
                status_code=status,
                error=BaseErrorOut(
                    message=message, message_code=result.status.value
                ),
            )
        return response
