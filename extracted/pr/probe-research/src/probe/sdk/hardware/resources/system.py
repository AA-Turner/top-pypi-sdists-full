"""The psutil floor: CPU, memory, disk, network anywhere. The cgroup's limits are `cgroup.py`'s."""

from __future__ import annotations

import socket

from probe.generated.metric_names import (
    HW_CPU_UTILIZATION,
    HW_DISK_USED_PERCENT,
    HW_MEM_USED_PERCENT,
    HW_NET_RECV_BYTES_RATE,
    HW_NET_SENT_BYTES_RATE,
)

from probe.sdk.hardware.mappings import CounterTracker
from probe.sdk.hardware.types import HwSample


class SystemResource:
    def __init__(self, psutil_mod) -> None:
        self._psutil = psutil_mod
        self._counters = CounterTracker()
        # psutil's first non-blocking cpu_percent() is a meaningless 0.0: take it now so the first
        # sample (a sub-minute run's only one) measures the run.
        try:
            psutil_mod.cpu_percent(interval=None)
        except Exception:  # noqa: BLE001 -- a source never fails its creation
            pass

    @classmethod
    def create(cls):
        try:
            import psutil  # lazy: absence disables the source, never errors
        except ImportError:
            return None
        return cls(psutil)

    def probe(self) -> dict:
        return {
            "cpu_count": self._psutil.cpu_count(logical=True) or 1,
            "memory_total_bytes": self._psutil.virtual_memory().total,
            "hostname": socket.gethostname(),
        }

    def sample(self, ts: float) -> list[HwSample]:
        samples: list[HwSample] = []
        # Non-blocking: percent since the previous call (first call baselines at 0.0).
        cpu = self._psutil.cpu_percent(interval=None)
        samples.append(HwSample(HW_CPU_UTILIZATION, float(cpu), {}, "mean", ("min",)))
        samples.append(
            HwSample(
                HW_MEM_USED_PERCENT,
                float(self._psutil.virtual_memory().percent),
                {},
                "max",
            )
        )
        try:
            usage = self._psutil.disk_usage("/")
            samples.append(
                HwSample(HW_DISK_USED_PERCENT, float(usage.percent), {"mount": "/"}, "max")
            )
        except OSError:
            pass

        net = self._psutil.net_io_counters()
        for sid, key, raw in (
            ("net.sent", HW_NET_SENT_BYTES_RATE, net.bytes_sent),
            ("net.recv", HW_NET_RECV_BYTES_RATE, net.bytes_recv),
        ):
            rate = self._counters.observe(sid, float(raw), ts)
            if rate is not None:
                samples.append(HwSample(key, rate, {}, "mean"))
        return samples
