"""
Result sets: large activity outputs (Loki corpora, Prometheus scrapes, processed incident maps)
stored in the tool registry's `search_results` table instead of on a shared hostPath.

An activity saves the records and returns a small reference; the next activity (in this agent or
another one, e.g. the CNN service) loads the records back from the reference. No shared volume is
needed, and the data is tenant-scoped like everything else in the tool registry.

    from guardianhub.agents.result_sets import save_result_set, find_result_set, load_result_set, is_backed

    # producer
    hit = await find_result_set(tenant_id, cache_key, source="loki", max_age_hours=12)
    if hit:
        return {"attained": True, "data": {**hit.ref, "total_records": hit.count}}
    ref = await save_result_set(tenant_id, cache_key, records, source="loki")
    return {"attained": True, "data": {**ref, "total_records": len(records)}}

    # consumer
    if is_backed(upstream):
        records = await load_result_set(upstream, tenant_id)

Reference shape (merged into the activity's `data`):
    {"is_result_set_backed": True, "result_set_id": "<uuid>", "result_set_key": "<key>",
     "result_set_source": "<source>"}

Older outputs that point at a file (`is_file_backed` + `corpus_file_path` / `metrics_file_path`)
are still loaded, so in-flight workflows keep working during the migration.

Endpoints (tool registry, mounted under /data_registry):
    POST /data_registry/tools/results/create      store
    GET  /data_registry/tools/results?query=&source=&exact=true&limit=1   latest by key
    GET  /data_registry/tools/results/{id}        load
"""
import datetime
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)

_BASE_PATH = "/data_registry/tools/results"
_FILE_KEYS = ("corpus_file_path", "metrics_file_path", "file_path")


@dataclass
class ResultSetHit:
    ref: Dict[str, Any]
    data: Any
    count: int


def _base_url() -> str:
    return str(settings.endpoints.get("TOOL_REGISTRY_URL", "http://localhost:8000")).rstrip("/")


def _headers(tenant_id: str) -> Dict[str, str]:
    from guardianhub.agents.auth import agent_auth_headers

    headers = {"X-Tenant-ID": tenant_id, "Content-Type": "application/json", **agent_auth_headers()}
    service_key = (os.getenv("TOOL_REGISTRY_SERVICE_KEY") or "").strip()
    if service_key:
        headers["X-Service-Key"] = service_key
    return headers


def _count(data: Any) -> int:
    return len(data) if isinstance(data, (list, dict)) else (0 if data is None else 1)


def _ref(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "is_result_set_backed": True,
        "result_set_id": str(row.get("id")),
        "result_set_key": row.get("query"),
        "result_set_source": row.get("source"),
    }


def is_backed(upstream: Any) -> bool:
    """True if an activity output points at stored records (result set, or a legacy cache file)."""
    return isinstance(upstream, dict) and bool(upstream.get("is_result_set_backed") or upstream.get("is_file_backed"))


class ResultSetTooLarge(ValueError):
    """The records exceed RESULT_SET_MAX_BYTES: not sent, so one oversized write can't take the registry down."""


def result_set_max_bytes() -> int:
    return int(os.getenv("RESULT_SET_MAX_BYTES", str(25 * 1024 * 1024)))


async def save_result_set(tenant_id: str, key: str, data: Any, *, source: str,
                          metadata: Optional[Dict[str, Any]] = None, timeout: float = 30.0) -> Dict[str, Any]:
    """Store `data` under `key`; returns the reference to put in the activity output. Raises on failure,
    and raises ResultSetTooLarge (without calling the registry) above RESULT_SET_MAX_BYTES."""
    encoded = json.dumps(data, default=str)
    if len(encoded) > result_set_max_bytes():
        raise ResultSetTooLarge(f"{source}:{key} is {len(encoded):,} bytes (> RESULT_SET_MAX_BYTES "
                                f"{result_set_max_bytes():,}); reduce the query (window, resolution, limit)")
    body = {
        "query": key,
        "source": source,
        "results": {"records": json.loads(encoded), "record_count": _count(data)},
        "context_metadata": metadata or {},
    }
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(f"{_base_url()}{_BASE_PATH}/create", json=body, headers=_headers(tenant_id))
        resp.raise_for_status()
        row = resp.json()
    logger.info(f"💾 [RESULT_SET] Stored {body['results']['record_count']} record(s) as {source}:{key} ({row.get('id')})")
    return _ref(row)


async def find_result_set(tenant_id: str, key: str, *, source: str, max_age_hours: float,
                          timeout: float = 15.0) -> Optional[ResultSetHit]:
    """Latest result set stored under `key` if it is younger than `max_age_hours`, else None. Never raises."""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(
                f"{_base_url()}{_BASE_PATH}",
                params={"query": key, "source": source, "exact": "true", "limit": 1},
                headers=_headers(tenant_id),
            )
            resp.raise_for_status()
            rows = resp.json() or []
        if not rows:
            return None
        row = rows[0]
        created = datetime.datetime.fromisoformat(str(row.get("created_at")).replace("Z", "+00:00"))
        if created.tzinfo is None:
            created = created.replace(tzinfo=datetime.timezone.utc)
        age_hours = (datetime.datetime.now(datetime.timezone.utc) - created).total_seconds() / 3600.0
        if age_hours >= max_age_hours:
            return None
        data = (row.get("results") or {}).get("records")
        logger.info(f"⚡ [RESULT_SET] Reusing {source}:{key} ({row.get('id')}, {age_hours:.1f}h old)")
        return ResultSetHit(ref=_ref(row), data=data, count=_count(data))
    except Exception as e:
        logger.warning(f"⚠️ [RESULT_SET] Lookup for {source}:{key} failed ({e}); treating as a cache miss")
        return None


async def load_result_set(upstream: Dict[str, Any], tenant_id: Optional[str], *, default: Any = None,
                          timeout: float = 30.0) -> Any:
    """Records behind a reference (or a legacy cache file). Returns `default` if they can't be loaded."""
    if not isinstance(upstream, dict):
        return default

    if upstream.get("is_result_set_backed") and upstream.get("result_set_id"):
        if not tenant_id:
            logger.error("💥 [RESULT_SET] Cannot load a result set without a tenant id")
            return default
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(f"{_base_url()}{_BASE_PATH}/{upstream['result_set_id']}",
                                        headers=_headers(tenant_id))
                resp.raise_for_status()
                records = (resp.json().get("results") or {}).get("records")
            return default if records is None else records
        except Exception as e:
            logger.error(f"💥 [RESULT_SET] Failed loading result set {upstream.get('result_set_id')}: {e}")
            return default

    # Legacy: output written before the migration points at a file on the shared volume
    path = next((upstream.get(k) for k in _FILE_KEYS if upstream.get(k)), None)
    if upstream.get("is_file_backed") and path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"💥 [RESULT_SET] Failed reading legacy cache file {path}: {e}")
    return default
