"""Track Xray Start and Stop through the native event worker."""

from asyncio import create_subprocess_exec, gather, sleep, timeout, wait_for
from contextlib import AsyncExitStack
from os import environ
from pathlib import Path
from sys import executable
from typing import cast
from uuid import uuid4

import grpc
import orjson
import pytest
import trustme
import yaml
from dishka import AsyncContainer
from fastapi import FastAPI
from grpc import aio
from httpx import AsyncClient
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import select

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.apps.network.xray.instances.app.pipelines.operations import (
    OperationPipeline,
)
from src.apps.network.xray.instances.domain.enums.operations import (
    OperationAction,
)
from src.apps.network.xray.instances.infra.broker.config import BrokerConfig
from src.apps.network.xray.instances.infra.grpc.v1 import (
    instances_pb2,
    instances_pb2_grpc,
)
from src.apps.network.xray.instances.routers.schemas.operations import (
    OperationOutput,
)
from src.bootstrap.events import create_events
from src.bootstrap.outbox import pending
from src.settings.config import CoreSettings, NatsConfig

pytestmark = pytest.mark.integration
KEY = "isolated-xray-start-key"
DIGEST = "ab" * 32


class InstanceServer(instances_pb2_grpc.XrayInstancesServiceServicer):
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.stops: list[str] = []

    async def Start(
        self,
        request: instances_pb2.XrayInstanceRequest,
        context: aio.ServicerContext,
    ) -> instances_pb2.XrayInstanceStatus:
        self.calls.append(request.id)
        metadata = tuple(context.invocation_metadata() or ())
        if ("x-api-key", KEY) not in metadata:
            await context.abort(grpc.StatusCode.UNAUTHENTICATED)
        assert [field.name for field, _ in request.ListFields()] == ["id"]
        if request.id == "timeout":
            await context.abort(grpc.StatusCode.DEADLINE_EXCEEDED)
        return instances_pb2.XrayInstanceStatus(
            id=request.id,
            state=instances_pb2.XRAY_INSTANCE_STATE_READY,
            start_action=instances_pb2.XRAY_START_ACTION_STARTED,
            applied_config_sha256=DIGEST,
        )

    async def Stop(
        self,
        request: instances_pb2.XrayInstanceRequest,
        context: aio.ServicerContext,
    ) -> instances_pb2.XrayInstanceStatus:
        self.stops.append(request.id)
        metadata = tuple(context.invocation_metadata() or ())
        if ("x-api-key", KEY) not in metadata:
            await context.abort(grpc.StatusCode.UNAUTHENTICATED)
        assert [field.name for field, _ in request.ListFields()] == ["id"]
        if request.id == "stop-timeout":
            await context.abort(grpc.StatusCode.DEADLINE_EXCEEDED)
        state = (
            instances_pb2.XRAY_INSTANCE_STATE_STOPPING
            if request.id == "stop-pending"
            else instances_pb2.XRAY_INSTANCE_STATE_STOPPED
        )
        return instances_pb2.XrayInstanceStatus(id=request.id, state=state)


async def test_operations(
    app: FastAPI, client: AsyncClient, pg: CoreSettings, tmp_path: Path
) -> None:
    url = environ.get("PAPILIOVPN_TEST_NATS_URL")
    if not url:
        pytest.skip("Set PAPILIOVPN_TEST_NATS_URL to isolated JetStream")

    grants = {"network": int(AdminPermission.READ)}

    async def admin() -> AdminIdentity:
        return AdminIdentity(1, 1, grants, uuid4(), False)

    app.dependency_overrides[current_admin] = admin
    absent_url = "/admin/nodes/9999999/xray/instances/primary/start-operations"
    data = {"request_key": str(uuid4())}
    denied = await client.post(absent_url, json=data)
    assert denied.status_code == 403, denied.text
    grants["network"] |= AdminPermission.CREATE | AdminPermission.UPDATE
    invalid = await client.post(absent_url, json={"request_key": "invalid"})
    assert invalid.status_code == 422, invalid.text
    absent = await client.post(absent_url, json=data)
    assert absent.status_code == 404, absent.text

    ca = trustme.CA()
    cert = ca.issue_cert("127.0.0.1")
    pair = (cert.private_key_pem.bytes(), cert.cert_chain_pems[0].bytes())
    server = aio.server()
    remote = InstanceServer()
    instances_pb2_grpc.add_XrayInstancesServiceServicer_to_server(
        remote, server
    )
    port = server.add_secure_port(
        "127.0.0.1:0", grpc.ssl_server_credentials([pair])
    )

    async with AsyncExitStack() as stack:
        await server.start()
        stack.push_async_callback(server.stop, grace=None)
        connection = {
            "port": port,
            "api_key": KEY,
            "ca_pem": ca.cert_pem.bytes().decode(),
        }
        created = await client.post(
            "/admin/nodes",
            json={
                **connection,
                "name": "Xray Start test",
                "address": "127.0.0.1",
            },
        )
        assert created.status_code == 201, created.text
        node_id = created.json()["data"]["id"]
        root = f"/admin/nodes/{node_id}/xray/instances"
        request = f"{root}/primary/start-operations"
        accepted, repeated = await gather(
            client.post(request, json=data), client.post(request, json=data)
        )
        assert accepted.status_code == 202, accepted.text
        assert repeated.status_code == 202, repeated.text
        operation = accepted.json()["data"]
        assert operation["action"] == "start"
        assert operation["state"] == "queued"
        operation_id = operation["id"]
        path = f"{request}/{operation_id}"
        assert repeated.json()["data"] == operation
        latest = await client.post(request, json={"request_key": str(uuid4())})
        assert latest.status_code == 409, latest.text
        stop = f"{root}/primary/stop-operations"
        blocked = await client.post(stop, json={"request_key": str(uuid4())})
        assert blocked.status_code == 409, blocked.text
        reused = await client.post(stop, json=data)
        assert reused.status_code == 409, reused.text
        assert reused.json()["error"]["message_code"] == (
            "xray_operation_key_conflict"
        )
        wrong_action = await client.get(f"{stop}/{operation_id}")
        assert wrong_action.status_code == 404, wrong_action.text
        wrong_scope = await client.get(
            f"{root}/other/start-operations/{operation_id}"
        )
        assert wrong_scope.status_code == 404, wrong_scope.text
        assert not remote.calls

        container = cast(AsyncContainer, app.state.dishka_container)
        pipeline = await container.get(OperationPipeline)
        assert await pipeline.run(operation_id, OperationAction.STOP) is None
        async with container() as scope:
            uow = await scope.get(PGUnitOfWork)
            stmt = select(pending.c.payload).where(
                pending.c.queue == BrokerConfig.start_requested
            )
            result = await uow.execute(stmt)
            assert [
                orjson.loads(row)["event"] for row in result.scalars()
            ] == [{"operation_id": operation_id}]

        first_stop = f"{root}/stop-first/stop-operations"
        queued_stop = await client.post(first_stop, json=data)
        assert queued_stop.status_code == 202, queued_stop.text
        stop_id = queued_stop.json()["data"]["id"]
        blocked_start = await client.post(
            f"{root}/stop-first/start-operations",
            json={"request_key": str(uuid4())},
        )
        assert blocked_start.status_code == 409, blocked_start.text
        assert await pipeline.run(stop_id, OperationAction.START) is None

        timed = await client.post(
            f"{root}/timeout/start-operations", json=data
        )
        assert timed.status_code == 202, timed.text
        timed_id = timed.json()["data"]["id"]

        created = await client.post(
            "/admin/nodes",
            json={
                **connection,
                "name": "Changed target",
                "address": "127.0.0.2",
            },
        )
        assert created.status_code == 201, created.text
        target = f"/admin/nodes/{created.json()['data']['id']}"
        stale_url = f"{target}/xray/instances/primary/start-operations"
        stale = await client.post(stale_url, json=data)
        assert stale.status_code == 202, stale.text
        stale_id = stale.json()["data"]["id"]
        changed = await client.patch(
            target, json={"api_key": "other-test-key"}
        )
        assert changed.status_code == 200, changed.text

        settings = pg.model_copy(update={"nats": NatsConfig(servers=[url])})
        worker = create_events(settings)
        stack.push_async_callback(worker.stop)
        await worker.start()
        config = tmp_path / "relay.yml"
        config.write_text(yaml.safe_dump(settings.model_dump(mode="json")))
        relay = await create_subprocess_exec(
            str(Path(executable).with_name("faststream")),
            "run",
            "src.entrypoints.outbox:app",
            env={**environ, "PAPILIO_CONFIG": str(config)},
        )

        async def stop_relay() -> None:
            if relay.returncode is None:
                relay.terminate()
                try:
                    await wait_for(relay.wait(), timeout=5)
                except TimeoutError:
                    relay.kill()
                    await relay.wait()

        stack.push_async_callback(stop_relay)

        ready = await completed(client, path)
        assert ready.state == "ready"
        assert ready.applied_config_sha256 == DIGEST
        assert ready.started_at and ready.finished_at
        failed = await completed(
            client, f"{root}/timeout/start-operations/{timed_id}"
        )
        assert failed.state == "unknown"
        assert failed.reason == "xray_start_timeout"
        rejected = await completed(client, f"{stale_url}/{stale_id}")
        assert rejected.state == "rejected"
        assert rejected.reason == "node_changed"
        assert await pipeline.run(operation_id, OperationAction.START) is None
        assert sorted(remote.calls) == ["primary", "timeout"]

        first_result = await completed(client, f"{first_stop}/{stop_id}")
        assert first_result.state == "stopped"
        assert first_result.action == "stop"

        stop_data = {"request_key": str(uuid4())}
        queued, replay = await gather(
            client.post(stop, json=stop_data),
            client.post(stop, json=stop_data),
        )
        assert queued.status_code == replay.status_code == 202
        stopped_id = queued.json()["data"]["id"]
        assert replay.json()["data"]["id"] == stopped_id
        stopped = await completed(client, f"{stop}/{stopped_id}")
        assert stopped.state == "stopped"
        assert stopped.applied_config_sha256 is None
        assert stopped.reason is None
        assert await pipeline.run(stopped_id, OperationAction.STOP) is None

        for instance, reason in (
            ("stop-timeout", "xray_stop_timeout"),
            ("stop-pending", "xray_stop_unconfirmed"),
        ):
            stop_path = f"{root}/{instance}/stop-operations"
            response = await client.post(stop_path, json=data)
            assert response.status_code == 202, response.text
            id = response.json()["data"]["id"]
            outcome = await completed(client, f"{stop_path}/{id}")
            assert outcome.state == "unknown"
            assert outcome.reason == reason
        assert sorted(remote.stops) == [
            "primary",
            "stop-first",
            "stop-pending",
            "stop-timeout",
        ]


async def completed(client: AsyncClient, path: str) -> OperationOutput:
    async with timeout(8):
        response = await client.get(path)
        assert response.status_code == 200, response.text
        result = OperationOutput.model_validate(response.json()["data"])
        while result.state in ("queued", "running"):
            await sleep(0.05)
            response = await client.get(path)
            assert response.status_code == 200, response.text
            result = OperationOutput.model_validate(response.json()["data"])
    return result
