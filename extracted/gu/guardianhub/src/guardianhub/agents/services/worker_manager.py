import asyncio
from typing import Dict, Optional
from temporalio.client import Client
from guardianhub.services import TenantContainerRegistry, ServiceFlavor
from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)

class TenantWorkerManager:
    """
    Sovereign SDK Service: Dynamically provisions, monitors, and cleans up
    tenant-bound Temporal workers at runtime.
    """
    _instance: Optional["TenantWorkerManager"] = None

    def __init__(self, specialist=None):
        self.specialist = specialist
        self.active_workers: Dict[str, asyncio.Task] = {}
        self.temporal_clients: Dict[str, Client] = {}

    @classmethod
    def get_instance(cls, specialist=None) -> "TenantWorkerManager":
        """Singleton accessor to ensure a single worker manager exists across the app."""
        if cls._instance is None:
            cls._instance = cls(specialist=specialist)
        elif specialist is not None and cls._instance.specialist is None:
            cls._instance.specialist = specialist
        return cls._instance

    async def ensure_tenant_worker(self, tenant_id: str):
        """
        Idempotently spins up a Temporal worker for a specific tenant namespace
        if one is not already active.
        """
        if not tenant_id:
            # No default tenant: a guessed one starts a worker for a tenant this cluster may not have
            raise ValueError("ensure_tenant_worker: no tenant")

        # Check if active and healthy
        if tenant_id in self.active_workers and not self.active_workers[tenant_id].done():
            return

        logger.info(f"🚀 [SDK_WORKER_MANAGER] Initializing dynamic worker for tenant: '{tenant_id}'")

        try:
            from guardianhub.agents.workflows.muscle_factory import MuscleFactory

            # Fetch tenant-scoped container & Temporal client
            container = await TenantContainerRegistry.get_container(
                tenant_id=tenant_id,
                flavors=[ServiceFlavor.CORE, ServiceFlavor.KNOWLEDGE, ServiceFlavor.WORKFLOW]
            )
            temporal_client = container.temporal_client
            self.temporal_clients[tenant_id] = temporal_client

            # Instantiate worker via SDK MuscleFactory
            worker = MuscleFactory.create_worker(temporal_client, self.specialist)

            # Spawn managed supervisor task
            task = asyncio.create_task(self._run_worker_supervisor(tenant_id, worker))
            self.active_workers[tenant_id] = task

            logger.info(
                f"✅ [SDK_WORKER_MANAGER] Worker online for tenant: '{tenant_id}' "
                f"on queue: '{settings.specialist.task_queue}'"
            )

        except Exception as e:
            logger.error(
                f"❌ [SDK_WORKER_MANAGER] Failed to spin up worker for tenant '{tenant_id}': {e}",
                exc_info=True
            )

    async def _run_worker_supervisor(self, tenant_id: str, worker):
        """Auto-recovering supervisor loop for individual tenant workers."""
        while True:
            try:
                await worker.run()
                logger.warning(f"⚠️ [SDK_WORKER_MANAGER] Worker for '{tenant_id}' exited. Restarting...")
            except asyncio.CancelledError:
                logger.info(f"🛑 [SDK_WORKER_MANAGER] Worker task cancelled for tenant: '{tenant_id}'")
                break
            except Exception as e:
                logger.error(f"🚨 [SDK_WORKER_MANAGER] Crash in worker '{tenant_id}': {e}. Retrying in 5s...")
                await asyncio.sleep(5)

    async def shutdown_all(self):
        """Cleanly stops all running worker tasks across all tenants."""
        logger.info(f"🛑 [SDK_WORKER_MANAGER] Cancelling {len(self.active_workers)} active tenant workers...")
        for tenant_id, task in self.active_workers.items():
            if not task.done():
                task.cancel()
        await asyncio.gather(*self.active_workers.values(), return_exceptions=True)
        self.active_workers.clear()
        self.temporal_clients.clear()