"""Langfuse Manager for singleton connection management.

This module provides a manager that ensures only one instance of the Langfuse
client is created and used throughout the application.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

import httpx
from langfuse import Langfuse

from guardianhub import get_logger
from guardianhub.config.settings import settings
from guardianhub.observability.otel_helper import configure_resource

LOGGER = get_logger(__name__)

# TODO: For future reference - ThreadPool impl to handle multiple connection
class LangfuseManager:
    """Langfuse clients, one per project (host + public key), and which project each tenant uses.

    Tenant settings are hydrated from Vault into the process-wide `settings`, so they hold whichever tenant loaded
    last. register_tenant() keeps each tenant's keys as they were loaded, and for_tenant() returns that tenant's
    client: a mission's traces go to its own tenant's project even when the worker serves several tenants.
    get_instance() keeps its old meaning (the project in the current settings) for callers without a tenant.
    """
    _client: Optional[Langfuse] = None
    _initialized = False
    _current_host: Optional[str] = None
    _current_public_key: Optional[str] = None
    _clients: Dict[Tuple[Optional[str], str], Langfuse] = {}
    _tenant_keys: Dict[str, Tuple[Optional[str], str, str]] = {}

    @classmethod
    def register_tenant(cls, tenant_id: Optional[str]) -> None:
        """Remember the tenant's Langfuse project from the settings just hydrated for it."""
        if not tenant_id:
            return
        host = settings.endpoints.get("LANGFUSE_HOST")
        pk = settings.credentials.get("LANGFUSE_PUBLIC_KEY")
        sk = settings.credentials.get("LANGFUSE_SECRET_KEY")
        if pk and sk:
            cls._tenant_keys[str(tenant_id)] = (host, pk, sk)
            LOGGER.info(f"Langfuse project for tenant '{tenant_id}' registered (host {host})")

    @classmethod
    def for_tenant(cls, tenant_id: Optional[str]) -> Optional[Langfuse]:
        """The tenant's own client; the current settings' client when the tenant was never registered."""
        keys = cls._tenant_keys.get(str(tenant_id)) if tenant_id else None
        if not keys:
            return cls.get_instance()
        host, pk, sk = keys
        return cls._clients.get((host, pk)) or cls._create(host, pk, sk)

    @classmethod
    def _create(cls, host: Optional[str], pk: str, sk: str, **kwargs) -> Optional[Langfuse]:
        try:
            LOGGER.info(f"🚀 Initializing New Langfuse Client for Host: {host}")
            # Langfuse's span processor exports every span on the tracer provider unless told otherwise:
            # keep the HTTP plumbing (it goes to the collector / Tempo) out of Langfuse.
            from guardianhub.observability.trace_routing import INFRASTRUCTURE_SCOPES
            kwargs.setdefault("blocked_instrumentation_scopes", list(INFRASTRUCTURE_SCOPES))
            # Its own tracer provider: the client exports the spans it writes (phases, steps, generations), not every
            # span of the process to every tenant's project. The process's OTel spans reach Langfuse through the
            # SDK's exporter, mission spans only (trace_routing.for_langfuse). LANGFUSE_PRIVATE_PROVIDER=false: before.
            import os as _os
            if _os.getenv("LANGFUSE_PRIVATE_PROVIDER", "true").strip().lower() not in ("false", "0", "no", "off"):
                try:
                    from opentelemetry.sdk.trace import TracerProvider
                    kwargs.setdefault("tracer_provider", TracerProvider())
                except ImportError:
                    pass
            client = Langfuse(public_key=pk, secret_key=sk, host=host, **kwargs)
            if not cls._authenticated(client):
                return None                      # not cached: the next call tries again
            cls._clients[(host, pk)] = client
            return client
        except Exception as exc:
            LOGGER.exception("Failed to initialize Langfuse client: %s", exc)
            return None

    @classmethod
    def _authenticated(cls, client: Langfuse) -> bool:
        try:
            if client.auth_check():
                LOGGER.info("✅ Successfully authenticated with Langfuse")
                return True
            LOGGER.warning("❌ Failed to authenticate with Langfuse - Invalid credentials")
        except httpx.ConnectError as e:
            LOGGER.error(f"❌ Could not connect to Langfuse server: {str(e)}. "
                         "Please check your network connection and Langfuse server status.")
        except Exception as e:
            LOGGER.error(f"❌ Error connecting to Langfuse: {str(e)}", exc_info=True)
        return False

    @classmethod
    def get_instance(
            cls,
            public_key: Optional[str] = None,
            secret_key: Optional[str] = None,
            host: Optional[str] = None,
            **kwargs
    ) -> Optional[Langfuse]:

        # 1. Resolve what the host SHOULD be right now
        target_host = host or settings.endpoints.get("LANGFUSE_HOST")
        target_pk = public_key or settings.credentials.get("LANGFUSE_PUBLIC_KEY")
        target_sk = secret_key or settings.credentials.get("LANGFUSE_SECRET_KEY")

        # 2. One client per project: a tenant switch picks (or creates) that project's client; the others stay
        if cls._client and cls._current_host == target_host and cls._current_public_key == target_pk:
            return cls._client

        # 3. Validation
        if not target_pk or not target_sk:
            LOGGER.warning("Langfuse credentials missing. Skipping initialization.")
            return None

        # 4. Cached or new
        client = cls._clients.get((target_host, target_pk)) or cls._create(target_host, target_pk, target_sk, **kwargs)
        cls._client = client
        cls._current_host = target_host if client else None
        cls._current_public_key = target_pk if client else None
        cls._initialized = client is not None
        return client

    @classmethod
    def check_langfuse_connection(cls) -> bool:
        """
        Check if the Langfuse connection is valid by attempting to authenticate.

        Returns:
            bool: True if the connection is valid, False otherwise
        """
        if not cls._client:
            LOGGER.warning("Langfuse client is not initialized")
            return False

        try:
            # Test the connection with a timeout to prevent hanging
            is_authenticated = cls._client.auth_check()
            if is_authenticated:
                LOGGER.info("✅ Successfully authenticated with Langfuse")
                return True
            else:
                LOGGER.warning("❌ Failed to authenticate with Langfuse - Invalid credentials")
                return False
        except httpx.ConnectError as e:
            LOGGER.error(f"❌ Could not connect to Langfuse server: {str(e)}. "
                         "Please check your network connection and Langfuse server status.")
            return False
        except Exception as e:
            LOGGER.error(f"❌ Error connecting to Langfuse: {str(e)}", exc_info=True)
            return False

    @classmethod
    def flush(cls) -> None:
        """Flushes the managed Langfuse client instance."""
        if cls._client:
            cls._client.flush()
            LOGGER.info("Langfuse manager flushed the client.")

    @classmethod
    def reset(cls) -> None:
        """Forget the current project (settings changed); clients stay cached per project, so another tenant's
        in-flight spans are not lost."""
        if cls._client:
            cls._client.flush()
            cls._client = None
        cls._initialized = False
        cls._current_host = None
        cls._current_public_key = None
        LOGGER.info("Langfuse manager reset - new client can be initialized")
