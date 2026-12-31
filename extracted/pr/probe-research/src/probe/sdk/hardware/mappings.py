"""The single Prometheus-name → hardware-rail translation table.

Shared by the exporter scraper (phase 1a) and the PromQL source (phase 1b) so tiers cannot drift.
Entries carry the `hw/` key, label->coord mapping, counter-vs-gauge, declared agg and stall
companions. The default pack covers DCGM-exporter, node_exporter and cAdvisor; users extend it
declaratively (fleets rewrite labels via relabel_configs, so overrides are the supported path).
"""

from __future__ import annotations

from dataclasses import dataclass

from probe.generated.metric_names import (
    HW_DISK_AVAILABLE_BYTES,
    HW_GPU_MEMORY_USED_BYTES,
    HW_GPU_POWER_WATTS,
    HW_GPU_TEMP,
    HW_GPU_UTILIZATION,
    HW_MEM_AVAILABLE_BYTES,
    HW_NET_RECV_BYTES_RATE,
    HW_NET_SENT_BYTES_RATE,
    HW_PROCESS_CPU_SECONDS_RATE,
    HW_PROCESS_CPU_THROTTLED_PERIODS_RATE,
    HW_PROCESS_MEMORY_WORKING_SET_BYTES,
)
from probe.generated.units import BYTES_PER_MIB


#: DCGM reports framebuffer memory in MiB; the `hw/` keys say bytes.
MIB = BYTES_PER_MIB


@dataclass
class Mapped:
    key: str
    coords: dict
    kind: str  # "gauge" | "counter"
    agg: str
    companions: tuple = ()
    #: Multiplies the exporter's value into the key's unit (MiB -> bytes).
    scale: float = 1.0


# Entry spec: key, coord_labels {label -> coord}, kind, agg, companions,
# int_coords (coord names coerced to int — device indices are integer coords),
# scale (exporter unit -> the key's unit; 1 when they already agree).
_DEFAULT: dict[str, dict] = {
    # --- DCGM-exporter (NVIDIA fleet) ---
    "DCGM_FI_DEV_GPU_UTIL": {
        "key": HW_GPU_UTILIZATION,
        "coord_labels": {"gpu": "gpu"},
        "int_coords": ("gpu",),
        "kind": "gauge",
        "agg": "mean",
        "companions": ("min",),
    },
    "DCGM_FI_DEV_FB_USED": {
        "key": HW_GPU_MEMORY_USED_BYTES,
        "coord_labels": {"gpu": "gpu"},
        "int_coords": ("gpu",),
        "kind": "gauge",
        "agg": "max",
        "scale": MIB,  # dcgm-exporter: "Framebuffer memory used (in MiB)"; NVML gives bytes
    },
    "DCGM_FI_DEV_GPU_TEMP": {
        "key": HW_GPU_TEMP,
        "coord_labels": {"gpu": "gpu"},
        "int_coords": ("gpu",),
        "kind": "gauge",
        "agg": "max",
    },
    "DCGM_FI_DEV_POWER_USAGE": {
        "key": HW_GPU_POWER_WATTS,
        "coord_labels": {"gpu": "gpu"},
        "int_coords": ("gpu",),
        "kind": "gauge",
        "agg": "mean",
    },
    # --- node_exporter (host) ---
    "node_memory_MemAvailable_bytes": {
        "key": HW_MEM_AVAILABLE_BYTES,
        "kind": "gauge",
        # min: pressure is the LOWEST headroom in the window ('last' is not in SERVER_AGGS).
        "agg": "min",
    },
    "node_network_transmit_bytes_total": {
        "key": HW_NET_SENT_BYTES_RATE,
        "coord_labels": {"device": "nic"},
        "kind": "counter",
        "agg": "mean",
    },
    "node_network_receive_bytes_total": {
        "key": HW_NET_RECV_BYTES_RATE,
        "coord_labels": {"device": "nic"},
        "kind": "counter",
        "agg": "mean",
    },
    "node_filesystem_avail_bytes": {
        "key": HW_DISK_AVAILABLE_BYTES,
        "coord_labels": {"mountpoint": "mount"},
        "kind": "gauge",
        "agg": "min",  # lowest headroom; 'last' is not server-legal
    },
    # --- cAdvisor / kubelet (container-quota truth psutil cannot see) ---
    "container_cpu_usage_seconds_total": {
        "key": HW_PROCESS_CPU_SECONDS_RATE,
        "kind": "counter",
        "agg": "mean",
    },
    "container_memory_working_set_bytes": {
        "key": HW_PROCESS_MEMORY_WORKING_SET_BYTES,
        "kind": "gauge",
        "agg": "max",
    },
    "container_cpu_cfs_throttled_periods_total": {
        "key": HW_PROCESS_CPU_THROTTLED_PERIODS_RATE,
        "kind": "counter",
        "agg": "mean",
    },
}


class MappingPack:
    def __init__(self, table: dict[str, dict]) -> None:
        self._table = table

    @classmethod
    def default(cls) -> MappingPack:
        return cls(dict(_DEFAULT))

    def extend(self, entries: dict[str, dict]) -> MappingPack:
        return MappingPack({**self._table, **entries})

    def resolve(self, name: str, labels: dict[str, str]) -> Mapped | None:
        entry = self._table.get(name)
        if entry is None:
            return None
        coords: dict = {}
        int_coords = entry.get("int_coords", ())
        for label, coord in entry.get("coord_labels", {}).items():
            if label in labels:
                value = labels[label]
                coords[coord] = int(value) if coord in int_coords else value
        return Mapped(
            key=entry["key"],
            coords=coords,
            kind=entry["kind"],
            agg=entry["agg"],
            companions=tuple(entry.get("companions", ())),
            scale=float(entry.get("scale", 1.0)),
        )


class CounterTracker:
    """Per-series cumulative-counter → per-second-rate state.

    The first observation baselines (None). A negative delta means the exporter restarted: None and
    re-baseline, never the naive-delta spike.
    """

    def __init__(self) -> None:
        self._last: dict[str, tuple[float, float]] = {}  # sid -> (raw, ts)

    def observe(self, sid: str, raw: float, ts: float) -> float | None:
        prev = self._last.get(sid)
        self._last[sid] = (raw, ts)
        if prev is None:
            return None
        prev_raw, prev_ts = prev
        delta, dt = raw - prev_raw, ts - prev_ts
        if delta < 0 or dt <= 0:
            return None
        return delta / dt
