import asyncio
import logging
import re
from typing import Optional, Any, Dict, List
import httpx

from guardianhub.clients.log_reader import get_log_reader, recent_errors
from guardianhub.config.settings import settings
from guardianhub import get_logger
logger = get_logger(__name__)


class SovereignTelemetryProbe:
    """Active cluster probe client for Loki and Prometheus endpoints."""

    def __init__(
        self,
        loki_url: str = None,
        prometheus_url: str = None,
        timeout: float = 5.0,
    ):
        # 🟢 1. Safe default handling against NoneType settings returns
        default_loki = "http://loki-service.yantram-obs.svc.cluster.local:3100"
        default_prom = "http://kube-prometheus-kube-prome-prometheus.monitoring.svc.cluster.local:9090"

        raw_loki = loki_url or settings.endpoints.get("LOKI_URL") or default_loki
        raw_prom = prometheus_url or settings.endpoints.get("PROMETHEUS_URL") or default_prom

        self.loki_url = str(raw_loki).rstrip("/")
        self._log_url = loki_url  # only when the caller gave one; else the reader's own setting
        self.prometheus_url = str(raw_prom).rstrip("/")
        self.timeout = timeout

    @staticmethod
    def _clean_pod_name(pod_name: str) -> str:
        """Standardized Pod/CI identifier cleaner."""
        return re.sub(
            r"^(pod|deployment|service|container)[:\s]+",
            "",
            str(pod_name or ""),
            flags=re.IGNORECASE,
        ).strip()

    async def _exec_prom_query(self, client: httpx.AsyncClient, query: str) -> float:
        """Executes a PromQL instant query and returns a float value (0.0 on no data)."""
        value = await self._exec_prom_query_opt(client, query)
        return 0.0 if value is None else value

    async def _exec_prom_query_opt(self, client: httpx.AsyncClient, query: str) -> Optional[float]:
        """Like _exec_prom_query, but None when Prometheus has no series (or can't be reached)."""
        try:
            resp = await client.get(f"{self.prometheus_url}/api/v1/query", params={"query": query})
            if resp.status_code == 200:
                data = resp.json().get("data", {}).get("result", [])
                if data and len(data[0].get("value", [])) > 1:
                    return float(data[0]["value"][1])
        except Exception as e:
            logger.debug("Prometheus query warning for [%s]: %s", query, e)
        return None

    @staticmethod
    def _cadvisor_sum(metric: str, container_filter: str, pod_filter: str, rate: bool = False) -> str:
        """Per-container cAdvisor sum, falling back to the pod-level series. Some kubelets (k3s here) export
        cAdvisor only per pod cgroup with no `container` label, so `container!=""` alone matched nothing and
        every pod read as 0 MB / 0 cores."""
        def sel(f: str) -> str:
            return f"rate({metric}{{{f}}}[5m])" if rate else f"{metric}{{{f}}}"
        return f"sum({sel(container_filter)}) or sum({sel(pod_filter)})"

    async def query_loki_recent_errors(
        self,
        pod_name: str,
        namespace: str = "yantram-core",
        limit: int = 30,
        lookback_minutes: int = 15,
        raise_on_error: bool = False,
    ) -> List[str]:
        """The workload's recent error lines from the configured log source (guardianhub.clients.log_reader; the name
        predates other sources). raise_on_error: re-raise when it can't be read. By default an unreachable source
        returns [], which a caller judging stability cannot tell apart from "no errors"."""
        clean_pod = self._clean_pod_name(pod_name)
        if not clean_pod:
            return []
        try:
            reader = get_log_reader(timeout=self.timeout, url=self._log_url)
            return [l.text.strip() for l in await recent_errors(namespace, clean_pod, lookback_minutes, limit, reader)]
        except Exception as e:
            logger.warning(f"⚠️ [LOG PROBE WARN] Could not fetch logs for {clean_pod}: {type(e).__name__}: {e}")
            if raise_on_error:
                raise
            return []

    async def query_pod_golden_signals(
        self, pod_name: str, namespace: str = "yantram-core"
    ) -> Dict[str, Any]:
        """
        Executes parallel PromQL queries for Memory, CPU, Storage, and Network.
        Returns a clean 4-pillar telemetry payload for RECON.
        """
        clean_pod = self._clean_pod_name(pod_name)
        if not clean_pod:
            return {}

        c_filter = f'namespace="{namespace}", pod=~"{clean_pod}.*", container!="", container!="POD"'
        p_filter = f'namespace="{namespace}", pod=~"{clean_pod}.*"'
        ksm_filter = f'job="kube-state-metrics", namespace="{namespace}", pod=~"{clean_pod}.*", resource="memory"'

        cad = self._cadvisor_sum
        queries = {
            # 1. Memory (cAdvisor for usage, kube-state-metrics for limit)
            "ram_used_mb": f"({cad('container_memory_working_set_bytes', c_filter, p_filter)}) / 1024 / 1024",
            "ram_limit_mb": f"sum(kube_pod_container_resource_limits{{{ksm_filter}}}) / 1024 / 1024",
            # 2. CPU
            "cpu_cores_used": cad("container_cpu_usage_seconds_total", c_filter, p_filter, rate=True),
            "cpu_throttled_sec": cad("container_cpu_cfs_throttled_seconds_total", c_filter, p_filter, rate=True),
            # 3. Storage
            "disk_used_mb": f"({cad('container_fs_usage_bytes', c_filter, p_filter)}) / 1024 / 1024",
            "disk_write_kbs": f"({cad('container_fs_writes_bytes_total', c_filter, p_filter, rate=True)}) / 1024",
            # 4. Network
            "net_rx_kbs": f"sum(rate(container_network_receive_bytes_total{{{p_filter}}}[5m])) / 1024",
            "net_tx_kbs": f"sum(rate(container_network_transmit_bytes_total{{{p_filter}}}[5m])) / 1024",
            # 5. Restarts
            "restarts_15m": f"sum(increase(kube_pod_container_status_restarts_total{{{p_filter}}}[15m]))",
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            tasks = [self._exec_prom_query_opt(client, q) for q in queries.values()]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        raw = dict(zip(queries.keys(), [r if isinstance(r, float) else None for r in results]))
        # Series this Prometheus does not have read as 0.0 below for compatibility; this list says which
        # zeros mean "not measured" rather than "measured zero"
        unavailable = sorted(k for k, v in raw.items() if v is None)
        res_dict = {k: (0.0 if v is None else v) for k, v in raw.items()}

        has_limit = res_dict["ram_limit_mb"] > 0.0
        ram_pct = (
            round((res_dict["ram_used_mb"] / res_dict["ram_limit_mb"]) * 100, 2)
            if has_limit
            else 0.0
        )

        return {
            "target_pod": clean_pod,
            "namespace": namespace,
            "memory": {
                "used_mb": round(res_dict["ram_used_mb"], 2),
                "limit_mb": round(res_dict["ram_limit_mb"], 2) if has_limit else "UNBOUNDED",
                "usage_pct": ram_pct,
                "has_limit": has_limit,
            },
            "cpu": {
                "cores_used": round(res_dict["cpu_cores_used"], 3),
                "throttled_sec_5m": round(res_dict["cpu_throttled_sec"], 3),
                "is_throttled": res_dict["cpu_throttled_sec"] > 0.1,
            },
            "storage": {
                "used_mb": round(res_dict["disk_used_mb"], 2),
                "write_rate_kbs": round(res_dict["disk_write_kbs"], 2),
            },
            "network": {
                "rx_kbs": round(res_dict["net_rx_kbs"], 2),
                "tx_kbs": round(res_dict["net_tx_kbs"], 2),
            },
            "lifecycle": {
                "restarts_15m": int(res_dict["restarts_15m"]),
            },
            "unavailable_signals": unavailable,
        }

    async def query_prometheus_pod_health(
        self, pod_name: str, namespace: str = "yantram-core"
    ) -> Dict[str, Any]:
        """
        Queries Prometheus using kube-state-metrics for declared limits/requests
        and cAdvisor for live working set memory and restart velocity.
        """
        clean_pod = self._clean_pod_name(pod_name)
        if not clean_pod:
            return {}

        cadvisor_filter = f'namespace="{namespace}", pod=~"{clean_pod}.*", container!="", container!="POD"'
        ksm_filter = f'job="kube-state-metrics", namespace="{namespace}", pod=~"{clean_pod}.*", resource="memory"'

        pod_filter = f'namespace="{namespace}", pod=~"{clean_pod}.*"'
        queries = {
            "memory_used_mb": f"({self._cadvisor_sum('container_memory_working_set_bytes', cadvisor_filter, pod_filter)}) / 1024 / 1024",
            "memory_limit_mb": f"sum(kube_pod_container_resource_limits{{{ksm_filter}}}) / 1024 / 1024",
            "memory_request_mb": f"sum(kube_pod_container_resource_requests{{{ksm_filter}}}) / 1024 / 1024",
            "restarts_15m": f'sum(increase(kube_pod_container_status_restarts_total{{namespace="{namespace}", pod=~"{clean_pod}.*"}}[15m]))',
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            tasks = [self._exec_prom_query(client, q) for q in queries.values()]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        res_dict = dict(zip(queries.keys(), [r if isinstance(r, float) else 0.0 for r in results]))

        has_limit = res_dict["memory_limit_mb"] > 0.0
        usage_pct = (
            round((res_dict["memory_used_mb"] / res_dict["memory_limit_mb"]) * 100, 2)
            if has_limit
            else 0.0
        )

        return {
            "target_pod": clean_pod,
            "namespace": namespace,
            "memory_used_mb": round(res_dict["memory_used_mb"], 2),
            "memory_limit_mb": round(res_dict["memory_limit_mb"], 2) if has_limit else "UNBOUNDED",
            "memory_request_mb": round(res_dict["memory_request_mb"], 2),
            "memory_usage_pct": usage_pct,
            "has_memory_limit": has_limit,
            "restarts_15m": int(res_dict["restarts_15m"]),
            "prometheus_reachable": True,
        }