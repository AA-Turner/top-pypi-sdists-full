import httpx

from elementary_runtime import __version__
from elementary_runtime.config.runtime import RuntimeConfig
from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.consumer.event_consumer import TaskEventsConsumer
from elementary_runtime.coordinator.http import HttpConfig
from elementary_runtime.coordinator.orchestrator.config import OrchestratorConfig
from elementary_runtime.coordinator.orchestrator.connections import check_connections
from elementary_runtime.coordinator.orchestrator.lifecycle import StopSignal
from elementary_runtime.coordinator.orchestrator.registration import (
    register_until_accepted,
)
from elementary_runtime.coordinator.orchestrator.task_service import TaskService
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.execution.worker.task_worker import TaskWorker
from elementary_runtime.protocol.base import InstanceId
from elementary_runtime.protocol.enums import RuntimeStopReason
from elementary_runtime.protocol.instances import (
    ConnectionReport,
    RegisterInstanceRequest,
)
from elementary_runtime.warehouses.registry import WarehouseClientRegistry


class Orchestrator:
    def __init__(
        self,
        runtime_config: RuntimeConfig,
        instance_id: InstanceId,
        *,
        http_client: httpx.AsyncClient,
        warehouses: WarehouseClientRegistry,
        telemetry: TelemetrySender,
    ) -> None:
        self._runtime_config = runtime_config
        self._http_client = http_client
        self._warehouses = warehouses
        self._telemetry = telemetry
        self._http_config = HttpConfig.from_cloud_config(
            runtime_config.cloud, instance_id
        )
        self._config = OrchestratorConfig.from_runtime_config(runtime_config)
        self._api = CloudApi(self._http_config, http_client)
        self._stop = StopSignal()

    def request_stop(self) -> None:
        self._stop.request_stop()

    async def run(self) -> RuntimeStopReason:
        reports = await check_connections(
            self._warehouses,
            self._config.connection_check_timeout_seconds,
        )
        registered = await register_until_accepted(
            self._api,
            self._build_registration(reports),
            stop=self._stop,
            backoff=self._config.backoff,
        )
        if not registered:
            return RuntimeStopReason.GRACEFUL
        pool = self._create_pool()
        try:
            reason = await TaskService(
                config=self._config,
                api=self._api,
                consumer=TaskEventsConsumer(
                    self._http_config, client=self._http_client
                ),
                pool=pool,
                stop=self._stop,
                telemetry=self._telemetry,
            ).serve()
        finally:
            pool.shutdown()
        self._stop.raise_if_failed()
        return reason

    def _build_registration(
        self, reports: list[ConnectionReport]
    ) -> RegisterInstanceRequest:
        return RegisterInstanceRequest(
            display_name=self._runtime_config.instance.display_name,
            agent_version=__version__,
            supported_task_types=list(self._config.supported_task_types),
            connections=reports,
        )

    def _create_pool(self) -> WorkerPool:
        workers = [
            TaskWorker(clients=self._warehouses, limits=self._config.limits)
            for _ in range(self._config.max_concurrent_tasks)
        ]
        return WorkerPool(workers)
