"""Koyeb service pools: sandboxes Koyeb keeps ready for one sandbox definition."""

import hashlib
import json
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents.sdk.app import preflight
from mistralai.vibe_agents.sdk.app.config import KoyebApiAccess, KoyebSandboxRuntimeSettings
from mistralai.vibe_agents.sdk.authoring.errors import AgentsError
from mistralai.vibe_agents.sdk.sandbox.instance_types import with_runtime_memory_limits

if TYPE_CHECKING:
    from .koyeb import KoyebSandboxDefinition

logger = get_logger(__name__)

SERVICE_POOL_NAME_PREFIX = "agt-"
_SCOPE_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_SCOPE_MAX_LENGTH = 24
_DIGEST_LENGTH = 16
_LIST_PAGE_SIZE = 100
# A release creates the next definition's pool; a stale id only costs one failed claim and a create.
_POOL_ID_TTL_SECONDS = 60.0
# How much of a Koyeb error body a log keeps.
_ERROR_BODY_MAX_LENGTH = 500
_pool_ids: dict[str, tuple[str, float]] = {}
# Until when a pool found missing is not looked up again: an older worker's pool is deleted at each release.
_missing_pools: dict[str, float] = {}


@dataclass(frozen=True, slots=True)
class ServicePoolSync:
    name: str
    created: bool
    resized: bool


@dataclass(frozen=True, slots=True)
class ServicePoolsSync:
    pools: tuple[ServicePoolSync, ...]
    deleted: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ServicePoolClaim:
    claim_id: str
    service_id: str
    prewarmed: bool


@dataclass(frozen=True, slots=True)
class ClaimRecord:
    service_id: str
    request_id: str


def koyeb_service_spec(definition: "KoyebSandboxDefinition", settings: KoyebSandboxRuntimeSettings) -> dict[str, Any]:
    """The create arguments fixed for a sandbox's life; a service pool is created from the same ones."""

    spec: dict[str, Any] = {
        "image": definition.image,
        "instance_type": definition.instance_type,
        "region": definition.region,
        "env": (
            with_runtime_memory_limits(settings.extra_env, definition.instance_type)
            if definition.limit_runtime_memory
            else dict(settings.extra_env)
        )
        or None,
        "registry_secret": settings.registry_secret,
        "privileged": definition.privileged or definition.docker_daemon_enabled,
        "block_network": definition.egress.mode == "block_all",
        "outbound_allowlist": list(definition.egress.allow_cidrs) if definition.egress.mode == "custom" else None,
        "enable_mesh": definition.enable_mesh,
    }
    # Only when set, so the pools of a sandbox that sets neither keep their names. Koyeb runs the entrypoint as the
    # container's command and its args as the container's arguments: the image's CMD goes in args.
    if definition.entrypoint is not None:
        spec["entrypoint"] = list(definition.entrypoint)
    if definition.cmd is not None:
        spec["args"] = list(definition.cmd)
    return spec


def service_pool_name(
    definition: "KoyebSandboxDefinition",
    settings: KoyebSandboxRuntimeSettings,
    *,
    scope: str,
) -> str:
    """Name the pool of `definition` under `scope`; anything Koyeb fixes when it creates a pool changes it."""

    if len(scope) > _SCOPE_MAX_LENGTH or not _SCOPE_PATTERN.fullmatch(scope):
        raise ValueError(
            f"Service pool scope {scope!r} must be lowercase letters, digits and inner hyphens, "
            f"at most {_SCOPE_MAX_LENGTH} characters"
        )
    spec = json.dumps(koyeb_service_spec(definition, settings), sort_keys=True)
    digest = hashlib.sha256(spec.encode()).hexdigest()[:_DIGEST_LENGTH]
    return f"{_scope_prefix(scope)}{digest}"


async def sync_service_pools(
    pools: Sequence[tuple["KoyebSandboxDefinition", int]],
    *,
    scope: str,
    settings: KoyebSandboxRuntimeSettings | None = None,
) -> ServicePoolsSync:
    """Make the pool of each definition hold its size of sandboxes, and delete every other pool of `scope`.

    A delete removes the pool's unclaimed sandboxes; those already claimed keep running. A Session of an
    older worker version finds no pool for its definition and creates its sandbox. A pool that fails to sync or to
    delete does not stop the others: the first failure is raised once they are done.
    """

    if any(size < 0 for _, size in pools):
        raise ValueError(f"Service pool size must be at least 0, got {[size for _, size in pools]}")
    settings = settings or KoyebSandboxRuntimeSettings()
    names = [service_pool_name(definition, settings, scope=scope) for definition, _ in pools]
    if len(set(names)) != len(names):
        raise ValueError(f"Two definitions name the same service pool: {names}")
    access = settings.api_access()
    service_pool_class = _require_service_pools()
    owned_name = _owned_name_pattern(scope)
    owned = sorted(
        (pool for pool in await _list_pools(service_pool_class, access) if owned_name.fullmatch(pool.name)),
        key=lambda pool: pool.id,
    )
    # The lowest id of each wanted name, should Koyeb ever hold two pools of one name.
    kept = {pool.name: pool for pool in reversed(owned) if pool.name in names}
    synced: list[ServicePoolSync] = []
    failures: list[Exception] = []
    for (definition, size), name in zip(pools, names, strict=True):
        current = kept.get(name)
        created = resized = False
        try:
            if current is None:
                current = await _create_pool(
                    koyeb_service_spec(definition, settings), name=name, size=size, access=access
                )
                created = True
            elif current.size != size:
                await _resize_pool(current, size, access)
                resized = True
        except Exception as error:
            logger.warning(
                "koyeb_service_pool_sync_failed",
                pool_name=name,
                instance_type=definition.instance_type,
                size=size,
                **koyeb_error_fields(error),
            )
            failures.append(error)
            continue
        synced.append(ServicePoolSync(name=name, created=created, resized=resized))
        logger.info(
            "koyeb_service_pool_synced", pool_name=name, pool_id=current.id, size=size, created=created, resized=resized
        )
    kept_ids = {pool.id for pool in kept.values()}
    deleted: list[str] = []
    for pool in owned:
        if pool.id in kept_ids:
            continue
        try:
            await _delete_pool(pool, access)
        except Exception as error:
            logger.warning("koyeb_service_pool_delete_failed", pool_name=pool.name, **koyeb_error_fields(error))
            failures.append(error)
            continue
        deleted.append(pool.name)
    logger.info("koyeb_service_pools_deleted", scope=scope, deleted=deleted)
    if failures:
        raise failures[0]
    return ServicePoolsSync(pools=tuple(synced), deleted=tuple(deleted))


def koyeb_error_fields(error: BaseException) -> dict[str, object]:
    """Log fields of a failed Koyeb call: the error's type, and the status and response body of the Koyeb API error it
    wraps, which say what Koyeb refused. Never the error itself, which prints the response's headers, nor its
    traceback, whose locals hold the API token."""
    fields: dict[str, object] = {"error_type": type(error).__qualname__}
    cause: BaseException | None = error
    while cause is not None:
        status = getattr(cause, "status", None)
        if isinstance(status, int):
            fields["status"] = status
            fields["body"] = str(getattr(cause, "body", None) or "")[:_ERROR_BODY_MAX_LENGTH]
            return fields
        cause = cause.__cause__
    return fields


async def claim_from_service_pool(
    definition: "KoyebSandboxDefinition",
    settings: KoyebSandboxRuntimeSettings,
    access: KoyebApiAccess,
    *,
    request_id: str,
) -> ServicePoolClaim | None:
    """Claim a sandbox from the pool of `definition`; None when claims are off or the pool serves none.

    Replaying `request_id` returns the sandbox the first claim got, so a retried activity takes no second one.
    """

    scope = settings.service_pool_scope
    if scope is None:
        return None
    from koyeb.sandbox import (  # type: ignore[import-untyped]  # noqa: PLC0415
        PoolClaimError,
        ServicePoolError,
        claim_async,
    )

    name = service_pool_name(definition, settings, scope=scope)
    try:
        pool_id = await _pool_id(name, access)
        if pool_id is None:
            logger.info("koyeb_service_pool_missing", pool_name=name)
            return None
        claim = await claim_async(pool_id, request_id=request_id, api_token=access.token, host=access.host)
    except (PoolClaimError, ServicePoolError) as error:
        _pool_ids.pop(name, None)
        logger.warning("koyeb_service_pool_claim_failed", pool_name=name, error=str(error))
        return None
    logger.info("koyeb_service_pool_claimed", pool_name=name, service_id=claim.service_id, prewarmed=claim.prewarmed)
    return ServicePoolClaim(claim_id=claim.claim_id, service_id=claim.service_id, prewarmed=claim.prewarmed)


async def read_claim(claim_id: str, access: KoyebApiAccess) -> ClaimRecord:
    """The service and request id Koyeb recorded for the claim `claim_id`."""

    from koyeb.sandbox import get_claim_async  # noqa: PLC0415

    claim = await get_claim_async(claim_id, api_token=access.token, host=access.host)
    return ClaimRecord(service_id=str(claim.service_id or ""), request_id=str(claim.request_id or ""))


async def _pool_id(name: str, access: KoyebApiAccess) -> str | None:
    now = time.monotonic()
    cached = _pool_ids.get(name)
    if cached is not None and cached[1] > now:
        return cached[0]
    if _missing_pools.get(name, 0.0) > now:
        return None
    pools = await _require_service_pools().list(name=name, api_token=access.token, host=access.host)
    # The lowest id, the one sync_service_pools keeps, should Koyeb ever hold two pools of one name.
    pool_id: str | None = min((pool.id for pool in pools if pool.name == name), default=None)
    if pool_id is None:
        _missing_pools[name] = now + _POOL_ID_TTL_SECONDS
        return None
    _pool_ids[name] = (pool_id, now + _POOL_ID_TTL_SECONDS)
    return pool_id


def _scope_prefix(scope: str) -> str:
    return f"{SERVICE_POOL_NAME_PREFIX}{scope}-"


def _owned_name_pattern(scope: str) -> re.Pattern[str]:
    # The whole name, not the prefix: scope "vibe" must not own "agt-vibe-code-<digest>".
    return re.compile(rf"{re.escape(_scope_prefix(scope))}[0-9a-f]{{{_DIGEST_LENGTH}}}")


async def _list_pools(service_pool_class: Any, access: KoyebApiAccess) -> list[Any]:
    pools: list[Any] = []
    while True:
        page = await service_pool_class.list(
            limit=_LIST_PAGE_SIZE,
            offset=len(pools),
            api_token=access.token,
            host=access.host,
        )
        pools.extend(page)
        if len(page) < _LIST_PAGE_SIZE:
            return pools


async def _create_pool(spec: dict[str, Any], *, name: str, size: int, access: KoyebApiAccess) -> Any:
    # Through the API, not AsyncServicePool.create, which cannot set the mesh the pool's sandboxes must share
    # with created ones. A sandbox waiting in the pool must not sleep or scale to zero before it is claimed.
    service_pool_class = _require_service_pools()
    from koyeb.api_async.models.create_service_pool import (  # type: ignore[import-untyped]  # noqa: PLC0415
        CreateServicePool,
    )
    from koyeb.sandbox.clients import get_async_api_clients  # type: ignore[import-untyped]  # noqa: PLC0415
    from koyeb.sandbox.spec import SandboxSpec  # type: ignore[import-untyped]  # noqa: PLC0415

    definition = SandboxSpec(**spec, name=name, idle_timeout=0, enable_light_sleep=False).deployment_definition_dict()
    reply = await get_async_api_clients(access.token, access.host).service_pools.create_service_pool(
        service_pool=CreateServicePool(name=name, size=size, definition=definition)
    )
    return service_pool_class._from_model(reply.service_pool, access.token, access.host)


async def _resize_pool(pool: Any, size: int, access: KoyebApiAccess) -> None:
    # Koyeb refuses AsyncServicePool.update (400: PUT takes no update_mask); it takes the size with the pool's
    # definition, which listing a pool returns.
    from koyeb.api_async.models.update_service_pool import (  # type: ignore[import-untyped]  # noqa: PLC0415
        UpdateServicePool,
    )
    from koyeb.sandbox.clients import get_async_api_clients  # noqa: PLC0415

    await get_async_api_clients(access.token, access.host).service_pools.update_service_pool(
        id=pool.id, service_pool=UpdateServicePool(size=size, definition=pool.definition)
    )


async def _delete_pool(pool: Any, access: KoyebApiAccess) -> None:
    from koyeb.sandbox.clients import get_async_api_clients  # noqa: PLC0415

    await get_async_api_clients(access.token, access.host).service_pools.delete_service_pool(pool.id)


def _require_service_pools() -> Any:
    try:
        from koyeb.sandbox import AsyncServicePool  # noqa: PLC0415
    except ImportError as error:
        if error.name in {"koyeb", "koyeb.sandbox"}:
            raise AgentsError(preflight.missing_sandbox_extra("MistralSandbox", "cloud")) from error
        raise
    return AsyncServicePool
