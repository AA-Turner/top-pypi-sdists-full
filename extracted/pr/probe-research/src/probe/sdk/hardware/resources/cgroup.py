"""The job's cgroup-v2 limits: memory against the nearest limited cgroup above this process, and its CPU quota.

Its own source (family ``cgroup``), so a node_exporter that claims the ``system`` family never hides the limit.
"""

from __future__ import annotations

from pathlib import Path

from probe.generated.metric_names import (
    HW_CPU_QUOTA_CORES,
    HW_MEM_OOM_KILLS,
    HW_MEM_QUOTA_USED_PERCENT,
    HW_MEM_QUOTA_WORKING_SET_PERCENT,
)

from probe.sdk.hardware.types import HwSample
from probe.sdk.run.launch.oom import get_cgroup_v2_dir, read_cgroup_count


class CgroupResource:
    families = frozenset({"cgroup"})

    def __init__(
        self,
        cgroup_root: str = "/sys/fs/cgroup",
        process_cgroup: str = "/proc/self/cgroup",
        mountinfo: str = "/proc/self/mountinfo",
    ) -> None:
        self._root = Path(cgroup_root)
        # This process's own cgroup (a Slurm job, a systemd scope), else the mount's root (a container's namespace).
        self._own = get_cgroup_v2_dir(cgroup_root, process_cgroup, mountinfo) or self._root

    @classmethod
    def create(cls, cgroup_root: str = "/sys/fs/cgroup", process_cgroup: str = "/proc/self/cgroup"):
        """None off cgroup v2 (macOS, Windows, a v1-only host): nothing to read."""
        if not (Path(cgroup_root) / "cgroup.controllers").exists():
            return None
        return cls(cgroup_root, process_cgroup)

    def probe(self) -> dict:
        return {}

    def sample(self, ts: float) -> list[HwSample]:
        samples = self._build_memory_samples()
        group, cpu_max = self._find_limit("cpu.max", _is_cpu_limit)
        if group is not None:
            quota, period = (float(part) for part in cpu_max.split())
            # A constant reduces exactly under mean ('last' is not in SERVER_AGGS).
            samples.append(HwSample(HW_CPU_QUOTA_CORES, quota / period, {}, "mean"))
        return samples

    def _build_memory_samples(self) -> list[HwSample]:
        """Used (page cache included), working set (`memory.current` less the reclaimable `inactive_file`, as
        kubelet counts it) and the OOM killer's kills, against the limit. Nothing without a limit."""
        group, text = self._find_limit("memory.max", _is_memory_limit)
        if group is None:
            return []
        limit = float(text)
        samples: list[HwSample] = []
        current = self._read(group / "memory.current")
        if current and _is_count(current):
            used = float(current)
            samples.append(HwSample(HW_MEM_QUOTA_USED_PERCENT, used / limit * 100.0, {}, "max"))
            inactive = read_cgroup_count(group / "memory.stat", "inactive_file")
            if inactive is not None:
                working_set = max(0.0, used - inactive)
                samples.append(HwSample(HW_MEM_QUOTA_WORKING_SET_PERCENT, working_set / limit * 100.0, {}, "max"))
        kills = read_cgroup_count(group / "memory.events", "oom_kill")
        if kills is not None:
            samples.append(HwSample(HW_MEM_OOM_KILLS, float(kills), {}, "max"))
        return samples

    def _find_limit(self, name: str, is_limit) -> tuple[Path | None, str]:
        """The nearest cgroup from this process up to the mount's root whose ``name`` file sets a limit, and its text."""
        group = self._own
        while True:
            text = self._read(group / name)
            if text and is_limit(text):
                return group, text
            if group == self._root or self._root not in group.parents:
                return None, ""
            group = group.parent

    @staticmethod
    def _read(path: Path) -> str | None:
        try:
            return path.read_text().strip()
        except OSError:
            return None


def _is_count(text: str) -> bool:
    return text.isascii() and text.isdigit()


def _is_memory_limit(text: str) -> bool:
    return _is_count(text) and int(text) > 0  # "max" is no limit


def _is_cpu_limit(text: str) -> bool:
    parts = text.split()
    return len(parts) == 2 and all(_is_count(part) and int(part) > 0 for part in parts)
