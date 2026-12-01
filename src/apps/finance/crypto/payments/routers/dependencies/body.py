"""Read the bounded signed body shared by crypto callbacks."""

from http import HTTPStatus

from fastapi import HTTPException, Request

_MAX_BODY_BYTES = 16 * 1024


async def read_body(request: Request) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > _MAX_BODY_BYTES:
            raise HTTPException(
                status_code=HTTPStatus.REQUEST_ENTITY_TOO_LARGE
            )
        body.extend(chunk)
    data = bytes(body)
    return data
