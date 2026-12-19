import os
import asyncio
from enum import Enum
from typing import Any, Dict, List, Optional, Set

import httpx
from opentelemetry import trace

from guardianhub import get_logger
from guardianhub.agents.services.episodic_manager import EpisodicManager
from guardianhub.agents.services.memory_manager import MemoryManager
from guardianhub.clients.openclaw_http_client import OpenclawClient
from guardianhub.config.settings import settings

logger = get_logger(__name__)


class ServiceFlavor(str, Enum):
    CORE = "core"
    PERSISTENCE = "persistence"        # SQLAlchemy ORM (asyncpg)
    CHECKPOINTER = "checkpointer"      # Checkpointer (psycopg + langgraph)
    KNOWLEDGE = "mind"
    WORKFLOW = "muscle"
    GATEWAY_UPLINK = "satellite"


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def relational_engine_options(app_tag: str) -> Dict[str, Any]:
    """
    create_async_engine options for the tenant-silo pools (unit-tested).

    The pool used to recycle every connection after 60 s and give a new one 5 s to connect: a service doing a
    request a minute opened a fresh Postgres connection almost every time, and any connect slower than 5 s failed
    the request (tenant /v1/auth/me "Uncaught Exception ... TimeoutError" in asyncpg connect, seen by its callers
    as ReadTimeouts). Now:
      GH_DB_POOL_RECYCLE_S    540  under Postgres idle_session_timeout (600 s), so the server never kills a
                                   connection the pool still trusts; pool_pre_ping catches the ones it does
      GH_DB_CONNECT_TIMEOUT_S 15   room for a slow connect (busy server, checkpoint) instead of failing the request
      GH_DB_POOL_TIMEOUT_S    10   wait for a free pooled connection
      GH_DB_SSL               unset: asyncpg default (try SSL, fall back); "disable" skips the SSL request when the
                                   server has ssl=off (one round trip less per connect)
    """
    connect_args: Dict[str, Any] = {
        "timeout": _env_float("GH_DB_CONNECT_TIMEOUT_S", 15.0),
        "server_settings": {"application_name": app_tag},
    }
    if os.getenv("GH_DB_SSL", "").strip().lower() in ("disable", "false", "off", "0"):
        connect_args["ssl"] = False
    return {
        "echo": False,
        "pool_size": 2,
        "max_overflow": 3,
        "pool_timeout": _env_float("GH_DB_POOL_TIMEOUT_S", 10.0),
        "pool_recycle": int(_env_float("GH_DB_POOL_RECYCLE_S", 540)),
        "pool_pre_ping": True,
        "connect_args": connect_args,
    }


# ==============================================================================
# GLOBAL SHARED DATABASE POOL (Singleton across all ServiceContainers)
# ==============================================================================
class SharedDatabasePoolManager:
    # --- Checkpointer State (Raw psycopg) ---
    _pool: Optional[Any] = None
    _setup_done: bool = False
    _setup_lock: Optional[asyncio.Lock] = None

    # --- SQLAlchemy Engine Cache (asyncpg) ---
    _engines: Dict[str, Any] = {}
    _sessionmakers: Dict[str, Any] = {}

    # 1. Raw psycopg Pool for LangGraph Checkpointers (Lazy-loaded)
    @classmethod
    async def get_pool(cls, raw_db_url: str) -> Any:
        try:
            from psycopg_pool import AsyncConnectionPool
        except ImportError as exc:
            raise ImportError(
                "psycopg_pool is required for CHECKPOINTER flavor. "
                "Install it via guardianhub[brain] or guardianhub[full]."
            ) from exc

        if cls._pool is None or cls._pool.closed:
            clean_url = raw_db_url.replace("postgresql+asyncpg://", "postgresql://")
            clean_url = clean_url.replace("postgres+asyncpg://", "postgres://")
            separator = "&" if "?" in clean_url else "?"
            clean_url = f"{clean_url}{separator}application_name=orchestrator_checkpointer&connect_timeout=5"

            logger.info("Initializing SINGLETON AsyncConnectionPool for checkpointers...")
            cls._pool = AsyncConnectionPool(
                conninfo=clean_url,
                min_size=2,
                max_size=10,
                max_idle=60.0,
                max_lifetime=900.0,
                timeout=10.0,
                reconnect_timeout=15.0,
                open=False,
                kwargs={"autocommit": True},
                check=AsyncConnectionPool.check_connection
            )
            await cls._pool.open(wait=True)
            logger.info("Singleton checkpointer pool opened successfully.")
        return cls._pool

    @classmethod
    async def get_checkpointer(cls, raw_db_url: str) -> Any:
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        except ImportError as exc:
            raise ImportError(
                "langgraph is required for CHECKPOINTER flavor. "
                "Install it via guardianhub[mind] or guardianhub[full]."
            ) from exc

        # 1. Get the shared singleton connection pool
        pool = await cls.get_pool(raw_db_url)

        # 2. Return a dedicated saver instance pointing to the shared pool
        checkpointer = AsyncPostgresSaver(pool)

        # 3. Ensure DDL/setup runs only once across the application lifecycle
        if not cls._setup_done:
            if cls._setup_lock is None:
                cls._setup_lock = asyncio.Lock()

            async with cls._setup_lock:
                if not cls._setup_done:
                    await checkpointer.setup()
                    cls._setup_done = True
                    logger.info("AsyncPostgresSaver setup completed.")

        return checkpointer

    # 2. Bounded SQLAlchemy AsyncEngine Pool for Relational Tenant Silos (Lazy-loaded)
    @classmethod
    def get_relational_sessionmaker(cls, db_name: str, raw_db_url: str, use_admin: bool = False) -> Any:
        try:
            from sqlalchemy.ext.asyncio import (
                create_async_engine,
                AsyncSession,
                async_sessionmaker
            )
        except ImportError as exc:
            raise ImportError(
                "sqlalchemy is required for PERSISTENCE flavor. "
                "Install it via guardianhub[brain] or guardianhub[full]."
            ) from exc

        role = "admin" if use_admin else "app"
        cache_key = f"{db_name}_{role}"

        if cache_key not in cls._sessionmakers:
            url = raw_db_url
            if not url.startswith("postgresql+asyncpg://"):
                url = url.replace("postgresql://", "postgresql+asyncpg://")

            # Strip query string parameters to prevent asyncpg keyword errors
            clean_url = url.split("?")[0]
            app_tag = f"tenant_{role}_{db_name}"[:63]

            logger.info(f"Creating bounded SQLAlchemy Engine for Silo: [{db_name}] (role: {role})")
            engine = create_async_engine(clean_url, **relational_engine_options(app_tag))
            cls._engines[cache_key] = engine
            cls._sessionmakers[cache_key] = async_sessionmaker(
                bind=engine,
                class_=AsyncSession,
                expire_on_commit=False
            )

        return cls._sessionmakers[cache_key]

    @classmethod
    async def close_all(cls):
        """Global shutdown handler for all database pools and engines."""
        if cls._pool and not getattr(cls._pool, "closed", True):
            await cls._pool.close()
            cls._pool = None
            cls._setup_done = False
            logger.info("Shared checkpointer pool closed.")

        for key, engine in list(cls._engines.items()):
            await engine.dispose()
        cls._engines.clear()
        cls._sessionmakers.clear()
        logger.info("All shared SQLAlchemy relational engines disposed.")


# ==============================================================================
# Global(TENANT) SERVICE CONTAINER
# ==============================================================================
class ServiceContainer:
    """Tenant-aware service container: Shares underlying network and DB pools."""

    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self._http_client: Optional[httpx.AsyncClient] = None

        # Clients
        self.vector: Optional[Any] = None
        self.temporal_client: Optional[Any] = None
        self.llm: Optional[Any] = None
        self.registry: Optional[Any] = None
        self.graph: Optional[Any] = None
        self.checkpointer: Optional[Any] = None
        self._master_sessionmaker: Optional[Any] = None
        self.gateway_client: Optional[Any] = None
        self.openclaw_client: Optional[Any] = None
        self.discord_client: Optional[Any] = None

        self._episodic_manager: Optional[Any] = None
        self._memory_manager: Optional[Any] = None

        # Observability & Prompt Management
        self.langfuse: Optional[Any] = None

        self._active_flavors: Set[ServiceFlavor] = set()
        self.tracer: Optional[trace.Tracer] = None
        self._initialized = False

    async def initialize(self, flavors: List[ServiceFlavor]):
        if self._initialized:
            logger.warning(f"Container for tenant {self.tenant_id} already initialized, skipping")
            return

        self._active_flavors = set(flavors)
        logger.info(f"Initializing container for tenant {self.tenant_id} with flavors: {flavors}")

        try:
            if ServiceFlavor.CORE in self._active_flavors:
                from guardianhub.clients.ashtadhyaii_client import AshtadhyaiiClient
                from guardianhub.clients.discord_client import DiscordClient
                from guardianhub.clients.llm_client import LLMClient
                from guardianhub.clients.tool_registry_client import ToolRegistryClient

                self._http_client = httpx.AsyncClient(
                    limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
                    timeout=settings.endpoints.get("GLOBAL_TIMEOUT", 30.0)
                )
                self.tracer = trace.get_tracer(settings.service.name or "guardianhub-service")
                self.llm = LLMClient(shared_client=self._http_client)
                self.ashtadhyaii = AshtadhyaiiClient(shared_client=self._http_client)
                self.registry = ToolRegistryClient(http_client=self._http_client)
                self.discord_client = DiscordClient(shared_client=self._http_client)

            if ServiceFlavor.KNOWLEDGE in self._active_flavors:
                from guardianhub.clients.graph_db_client import GraphDBClient
                from guardianhub.clients.vector_client import VectorClient

                self.vector = VectorClient(shared_client=self._http_client)
                self.graph = GraphDBClient(shared_client=self._http_client)
                await self.vector.initialize()

            if ServiceFlavor.WORKFLOW in self._active_flavors:
                self.openclaw_client = OpenclawClient(shared_client=self._http_client)
                if self.temporal_client is None:
                    from temporalio.client import Client
                    from temporalio.converter import DataConverter
                    from guardianhub.agents.workflows.mission_trace_interceptor import client_interceptors

                    self.temporal_client = await Client.connect(
                        settings.endpoints.get("TEMPORAL_HOST_URL"),
                        namespace=self.tenant_id,
                        data_converter=DataConverter(),
                        # a mission's workflow starts inside the mission trace, then Temporal's own tracing
                        interceptors=client_interceptors(),
                    )

            if ServiceFlavor.CHECKPOINTER in self._active_flavors:
                db_url = (
                    f"postgresql+asyncpg://{settings.db.db_username}:"
                    f"{settings.db.db_password}@"
                    f"{settings.db.db_host}:{settings.db.db_port}/"
                    f"{settings.db.master_tenant_db}"
                )
                settings.endpoints.POSTGRES_URL = db_url
                self.checkpointer = await SharedDatabasePoolManager.get_checkpointer(db_url)

            if ServiceFlavor.PERSISTENCE in self._active_flavors:
                master_url = (
                    f"postgresql+asyncpg://{settings.db.db_username}:"
                    f"{settings.db.db_password}@"
                    f"{settings.db.db_host}:{settings.db.db_port}/"
                    f"{settings.db.master_tenant_db}"
                )
                self._master_sessionmaker = SharedDatabasePoolManager.get_relational_sessionmaker(
                    db_name=settings.db.master_tenant_db,
                    raw_db_url=master_url,
                    use_admin=True
                )

            self._initialized = True
            logger.info(f"Container for tenant {self.tenant_id} initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize container for tenant {self.tenant_id}: {e}", exc_info=True)
            self._initialized = False
            self._active_flavors = set()
            raise

    def get_tenant_session(self, db_name: Optional[str] = None) -> Any:
        """Yields an ORM AsyncSession from the shared pool for this tenant or a specified db."""
        logger.info(f"Getting tenant container session for {self.tenant_id}")
        target_db = db_name or f"db_{self.tenant_id}"
        url = (
            f"postgresql+asyncpg://{settings.db.db_username}:"
            f"{settings.db.db_password}@"
            f"{settings.db.db_host}:{settings.db.db_port}/"
            f"{target_db}"
        )
        factory = SharedDatabasePoolManager.get_relational_sessionmaker(target_db, url)
        return factory()

    async def ensure_db_healthy(self):
        """Ensures the underlying shared pool is healthy if checkpointer is enabled."""
        if ServiceFlavor.CHECKPOINTER in self._active_flavors:
            db_url = settings.endpoints.get("POSTGRES_URL")
            if db_url:
                self.checkpointer = await SharedDatabasePoolManager.get_checkpointer(db_url)

    async def shutdown(self):
        if self._http_client:
            await self._http_client.aclose()
        self.temporal_client = None
        self._initialized = False