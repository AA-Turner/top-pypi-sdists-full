import asyncio
import time
from typing import Optional, List, Dict
from guardianhub import get_logger
from .container import ServiceContainer, ServiceFlavor

logger = get_logger(__name__)
from guardianhub import DEFAULT_SYSTEM_TENANT_ID


class TenantContainerRegistry:
    _containers: Dict[str, ServiceContainer] = {}
    _initialization_errors: Dict[str, str] = {}  # Track initialization errors
    _initialization_times: Dict[str, float] = {}  # Track last initialization attempt
    _lock = asyncio.Lock()
    _INITIALIZATION_COOLDOWN = 30  # Seconds to wait before retrying failed initialization

    @classmethod
    async def get_container(cls, tenant_id: str, flavors: List[ServiceFlavor] = None) -> ServiceContainer:
        from opentelemetry import baggage

        # --- LOG 1: Entrada Inspection & Trace Context ---
        raw_input_tenant = tenant_id
        baggage_tenant = baggage.get_baggage("tenant_id")
        logger.debug(
            f"🔍 [ContainerRegistry:get_container] Input Request -> raw_tenant: '{raw_input_tenant}', "
            f"baggage_tenant: '{baggage_tenant}', flavors: {flavors}"
        )

        tenant_id = tenant_id or baggage_tenant
        if not tenant_id:
            logger.error(
                "❌ [ContainerRegistry] Identity Resolution Failed: Both raw_tenant and baggage_tenant are empty.")
            raise ValueError("Critical Identity Failure: tenant_id cannot be None or empty.")

        if not tenant_id:
            tenant_id = DEFAULT_SYSTEM_TENANT_ID
            logger.warning(
                f"⚠️ [ContainerRegistry] Defaulting tenant_id to System Tenant: '{DEFAULT_SYSTEM_TENANT_ID}'")

        if flavors is None:
            flavors = [ServiceFlavor.CORE]

        # --- LOG 2: Cooldown & Failure History Inspection ---
        if tenant_id in cls._initialization_errors:
            last_attempt = cls._initialization_times.get(tenant_id, 0)
            elapsed = time.time() - last_attempt
            if elapsed < cls._INITIALIZATION_COOLDOWN:
                error_msg = cls._initialization_errors[tenant_id]
                remaining = cls._INITIALIZATION_COOLDOWN - elapsed
                logger.error(
                    f"⛔ [ContainerRegistry:Cooldown] Tenant '{tenant_id}' locked. "
                    f"Previous error: '{error_msg}'. "
                    f"Cooldown remaining: {remaining:.1f}s / {cls._INITIALIZATION_COOLDOWN}s"
                )
                raise RuntimeError(f"Container initialization for tenant '{tenant_id}' failed: {error_msg}")

            logger.info(
                f"🔄 [ContainerRegistry:CooldownExpired] Cooldown period passed for tenant '{tenant_id}'. Retrying...")
            del cls._initialization_errors[tenant_id]
            del cls._initialization_times[tenant_id]

        # --- LOG 3: Fast Cache Lookup (Pre-Lock) ---
        if tenant_id in cls._containers:
            container = cls._containers[tenant_id]
            if container._initialized:
                logger.debug(
                    f"⚡ [ContainerRegistry:CacheHit] Returning active cached container for tenant: '{tenant_id}'")
                return container

            logger.warning(
                f"⚠️ [ContainerRegistry:StaleCache] Uninitialized container in cache for tenant '{tenant_id}'. Evicting.")
            del cls._containers[tenant_id]

        # --- LOG 4: Acquiring Lock ---
        logger.debug(f"🔒 [ContainerRegistry:Lock] Acquiring registry lock for tenant: '{tenant_id}'...")
        async with cls._lock:
            logger.debug(f"🔓 [ContainerRegistry:Lock] Lock acquired for tenant: '{tenant_id}'")

            # Double-check inside lock
            if tenant_id in cls._containers:
                container = cls._containers[tenant_id]
                if container._initialized:
                    logger.debug(
                        f"⚡ [ContainerRegistry:CacheHitSync] Returned container after acquiring lock for: '{tenant_id}'")
                    return container
                else:
                    logger.warning(
                        f"⚠️ [ContainerRegistry:StaleCacheSync] Removing uninitialized container (double-check) for: '{tenant_id}'")
                    del cls._containers[tenant_id]

            logger.info(f"🏗️ [ContainerRegistry:Build] Instantiating new ServiceContainer for tenant: '{tenant_id}'")
            container = ServiceContainer(tenant_id=tenant_id)

            try:
                # Hydration Logging
                logger.info(
                    f"💧 [ContainerRegistry:Hydrating] Starting Vault & Config Hydration for tenant: '{tenant_id}'")
                await cls._hydrate_tenant_credentials(container)

                # Initialization Logging
                logger.info(
                    f"⚙️ [ContainerRegistry:Initialize] Initializing container with flavors {flavors} for tenant: '{tenant_id}'")
                await container.initialize(flavors=flavors)

                cls._containers[tenant_id] = container
                logger.info(
                    f"✅ [ContainerRegistry:Success] Container for tenant '{tenant_id}' successfully initialized and cached.")
                return container

            except Exception as e:
                error_msg = str(e)
                cls._initialization_errors[tenant_id] = error_msg
                cls._initialization_times[tenant_id] = time.time()
                logger.error(
                    f"❌ [ContainerRegistry:Failure] Failed to initialize container for tenant '{tenant_id}'. "
                    f"Error: {error_msg} | Cooldown started ({cls._INITIALIZATION_COOLDOWN}s)",
                    exc_info=True
                )
                logger.debug(
                    f"🧹 [ContainerRegistry:Cleanup] Shutting down failed container instance for tenant: '{tenant_id}'")
                await container.shutdown()
                raise RuntimeError(f"Container initialization failed for tenant '{tenant_id}': {error_msg}") from e

    @classmethod
    async def _hydrate_tenant_credentials(cls, container: ServiceContainer):
        from guardianhub.config.vault_manager import VaultManager
        from guardianhub.config.settings import settings

        logger.info(f"🔄 [Hydration Flow] Context tenant setup initialized for: '{container.tenant_id}'")
        start_time = time.time()

        try:
            vault = VaultManager()
            logger.debug(f"🔑 [Hydration Flow:Vault] Syncing Vault session for tenant: '{container.tenant_id}'...")
            secrets = await vault.sync_tenant_session(container.tenant_id)

            secret_count = len(secrets) if isinstance(secrets, (dict, list)) else 'Unknown/None'
            logger.info(
                f"🔑 [Hydration Flow:VaultSuccess] Vault sync complete for '{container.tenant_id}'. Keys retrieved: {secret_count}")
        except Exception as e:
            logger.warning(f"⚠️ [Hydration Flow:VaultError] Vault hydration failed for '{container.tenant_id}': {e}",
                           exc_info=True)

        logger.debug(
            f"🛠️ [Hydration Flow:Overrides] Applying environment overrides for tenant: '{container.tenant_id}'...")
        settings.apply_environment_overrides()
        try:    # the tenant's Langfuse project, kept before the next tenant's hydration overwrites settings
            from guardianhub.clients.langfuse.manager import LangfuseManager
            LangfuseManager.register_tenant(container.tenant_id)
        except Exception as e:
            logger.warning(f"⚠️ [Hydration Flow] Langfuse project for '{container.tenant_id}' not registered: {e}")

        elapsed = (time.time() - start_time) * 1000
        logger.info(f"🚀 [Hydration Complete] Tenant '{container.tenant_id}' sealed successfully in {elapsed:.2f}ms.")

    @classmethod
    async def shutdown_all(cls):
        count = len(cls._containers)
        logger.info(f"🛑 [ContainerRegistry:Shutdown] Initiating shutdown for {count} active containers...")
        for tenant_id, container in list(cls._containers.items()):
            logger.debug(f"🧹 [ContainerRegistry:Shutdown] Closing container for tenant: '{tenant_id}'")
            await container.shutdown()
        cls._containers.clear()
        cls._initialization_errors.clear()
        cls._initialization_times.clear()
        logger.info("🏁 [ContainerRegistry:Shutdown] All containers and registry tracking states successfully cleared.")

    @classmethod
    def clear_tenant(cls, tenant_id: str):
        logger.info(f"🧹 [ContainerRegistry:ClearTenant] Manual cache clear requested for tenant: '{tenant_id}'")
        if tenant_id in cls._containers:
            del cls._containers[tenant_id]
            logger.debug(f"  └─ Container removed from cache for '{tenant_id}'")
        if tenant_id in cls._initialization_errors:
            del cls._initialization_errors[tenant_id]
            logger.debug(f"  └─ Error tracking cleared for '{tenant_id}'")
        if tenant_id in cls._initialization_times:
            del cls._initialization_times[tenant_id]
            logger.debug(f"  └─ Cooldown timers cleared for '{tenant_id}'")