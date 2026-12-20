"""
Per-tenant housekeeping run by the platform service that owns it (docs/plans/completed/agent-tiers-and-sentinels.md, step 2).

Akshi used to schedule these as sentinels for each tenant it served: the mission autopilot (Sutram), the mission reaper
(tool registry) and graph housekeeping (graph service). Housekeeping must not depend on an agent being subscribed, so
each service now runs its own job for every active tenant:

    from guardianhub.platform_jobs import PlatformJob, start_platform_jobs, call_self

    async def reap(tenant_id):
        return await call_self("POST", "/api/v1/mission-workbench/reap", tenant_id, params={"dry_run": "false"})

    tasks = start_platform_jobs([PlatformJob("mission-reaper", every_min=30, run=reap)])   # in the app's lifespan

- Tenants: the tenant service's GET /v1/agent-auth/platform/tenants (X-Service-Key: the platform key the service
  holds); PLATFORM_JOB_TENANTS (comma-separated) overrides it, and is the fallback when the tenant service cannot be
  read.
- Once per interval across replicas: a Redis lock `yantram:platform-job:<name>` (SET NX, expiring shortly before the
  next round). Without Redis every replica runs it, which the jobs tolerate (each is idempotent).
- PLATFORM_JOB_<NAME>_EVERY_MIN overrides a job's interval (NAME upper-cased, - as _); 0 switches it off.
  PLATFORM_JOBS_ENABLED=false switches all off (a developer's laptop).
- call_self calls the service's own endpoint for a tenant (http://127.0.0.1:$PORT), with X-Tenant-ID and
  X-Service-Key, so a job reuses the route Akshi used to call, auth and all.
"""
import asyncio
import os
import random
import re
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Optional

import httpx

from guardianhub import get_logger

logger = get_logger(__name__)

_TENANT_ID = re.compile(r"^[a-z][a-z0-9_-]{2,59}$")
LOCK_PREFIX = "yantram:platform-job:"


@dataclass
class PlatformJob:
    name: str
    every_min: float
    run: Callable[[str], Awaitable[Any]]
    first_delay_s: float = 60.0           # let the service finish starting
    per_tenant_timeout_s: float = 300.0

    def interval_min(self) -> float:
        raw = os.getenv(f"PLATFORM_JOB_{re.sub(r'[^A-Z0-9]', '_', self.name.upper())}_EVERY_MIN", "").strip()
        try:
            return float(raw) if raw else float(self.every_min)
        except ValueError:
            logger.warning(f"⚠️ [PLATFORM_JOB] {self.name}: interval '{raw}' is not a number; using {self.every_min}")
            return float(self.every_min)


def jobs_enabled() -> bool:
    return os.getenv("PLATFORM_JOBS_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")


def _env_tenants() -> List[str]:
    return [t for t in (x.strip() for x in os.getenv("PLATFORM_JOB_TENANTS", "").split(",")) if _TENANT_ID.fullmatch(t)]


async def active_tenants() -> List[str]:
    """PLATFORM_JOB_TENANTS when set; else the tenant service's active tenants; [] (logged) when neither answers."""
    pinned = _env_tenants()
    if pinned:
        return pinned
    from guardianhub.agents.auth import platform_service_key, tenant_service_url
    key = platform_service_key()
    if not key:
        logger.error("❌ [PLATFORM_JOB] no platform service key (PLATFORM_SERVICE_KEY / TOOL_REGISTRY_SERVICE_KEY): "
                     "cannot list tenants, so no housekeeping runs")
        return []
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(f"{tenant_service_url()}/v1/agent-auth/platform/tenants",
                                 headers={"X-Service-Key": key, "accept": "application/json"})
            r.raise_for_status()
            return [str(t.get("tenant_id")) for t in r.json() if _TENANT_ID.fullmatch(str(t.get("tenant_id")))]
    except Exception as e:
        logger.error(f"❌ [OUTAGE] [PLATFORM_JOB] tenant service unreadable ({type(e).__name__}: {e}); this round "
                     f"runs for no tenant")
        return []


async def call_self(method: str, path: str, tenant_id: str, *, params: Optional[Dict[str, Any]] = None,
                    json: Any = None, timeout: float = 180.0, base_url: Optional[str] = None) -> Dict[str, Any]:
    """The service's own route for one tenant, as a platform service. Raises on an HTTP error."""
    from guardianhub.agents.auth import platform_service_key
    base = base_url or os.getenv("PLATFORM_JOB_SELF_URL") or f"http://127.0.0.1:{os.getenv('PORT', '8000')}"
    headers = {"accept": "application/json", "X-Tenant-ID": tenant_id}
    key = platform_service_key()
    if key:
        headers["X-Service-Key"] = key
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.request(method, f"{base.rstrip('/')}{path}", params=params, json=json, headers=headers)
        r.raise_for_status()
        try:
            return r.json()
        except ValueError:
            return {"text": r.text[:500]}


async def _take_round(name: str, seconds: int) -> bool:
    """True when this replica runs the round (it got the lock, or there is no Redis to coordinate)."""
    try:
        host = os.getenv("REDIS_HOST") or os.getenv("REDIS__HOST")
        if not host:
            return True                                         # no Redis configured: nothing to coordinate
        import redis.asyncio as redis
        password = (os.getenv("REDIS_PASSWORD") or os.getenv("GH_REDIS__PASSWORD")
                    or os.getenv("REDIS__PASSWORD") or None)
        r = redis.Redis(host=host, port=int(os.getenv("REDIS_PORT", "6379")), password=password, socket_timeout=5)
        try:
            return bool(await r.set(f"{LOCK_PREFIX}{name}", os.getenv("HOSTNAME", "replica"), nx=True,
                                    ex=max(30, seconds)))
        finally:
            await r.aclose()
    except Exception as e:
        logger.warning(f"⚠️ [PLATFORM_JOB] {name}: Redis lock unavailable ({type(e).__name__}); running this round")
        return True


async def run_round(job: PlatformJob, tenants: Optional[List[str]] = None) -> Dict[str, Any]:
    """One round of a job for every tenant (one tenant's failure never stops the others)."""
    tenants = await active_tenants() if tenants is None else tenants
    report: Dict[str, Any] = {"ok": [], "failed": {}}
    for tenant_id in tenants:
        try:
            await asyncio.wait_for(job.run(tenant_id), timeout=job.per_tenant_timeout_s)
            report["ok"].append(tenant_id)
        except Exception as e:
            report["failed"][tenant_id] = f"{type(e).__name__}: {str(e)[:160]}"
    logger.info(f"🧹 [PLATFORM_JOB] {job.name}: {len(report['ok'])} tenant(s) done"
                + (f", failed {report['failed']}" if report["failed"] else ""))
    return report


async def _loop(job: PlatformJob) -> None:
    await asyncio.sleep(job.first_delay_s + random.uniform(0, 15))
    while True:
        every = job.interval_min()
        if every <= 0:
            logger.info(f"⏸️ [PLATFORM_JOB] {job.name} is off (interval 0)")
            return
        seconds = int(every * 60)
        try:
            if await _take_round(job.name, seconds - 10):
                await run_round(job)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error(f"❌ [PLATFORM_JOB] {job.name} round failed: {type(e).__name__}: {e}")
        await asyncio.sleep(seconds)


def start_platform_jobs(jobs: List[PlatformJob]) -> List[asyncio.Task]:
    """Starts each job's loop on the running event loop; cancel the returned tasks on shutdown."""
    if not jobs_enabled():
        logger.info("⏸️ [PLATFORM_JOB] PLATFORM_JOBS_ENABLED is off: no housekeeping jobs here")
        return []
    tasks = [asyncio.create_task(_loop(j), name=f"platform-job:{j.name}") for j in jobs]
    logger.info(f"🧹 [PLATFORM_JOB] started {[f'{j.name} every {j.interval_min():g} min' for j in jobs]}")
    return tasks
