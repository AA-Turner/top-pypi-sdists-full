# @scry.entry
# id: code.dashboard-insights-machine~5a70d970
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:insights", "insights", "topic:dashboard", "dashboard",
#        "topic:host-metrics", "host-metrics", "machine-specs"]
# summary: >
#   The box's specs for the Insights page: CPU count and model, total
#   memory and swap, each real filesystem's size, hostname, kernel release
#   and uptime, read from /proc, os and platform on each request. A field
#   that cannot be read is None (or an empty list), never an error. Also:
#   machine specs, vCPU count, CPU model name, MemTotal, read_machine,
#   insights machine object, how big is this box.
# rationale: >
#   The Insights charts show load and percent figures that mean nothing
#   without the size of the machine (originator, 2026-12-26).
# applies: >
#   adding a machine fact to the Insights page, debugging a missing CPU
#   model or memory total
# seeded_questions:
#   - "Where does the Insights page get the machine's specs?"
#   - "read_machine vcpus memory uptime"
# @scry.entry.end
"""The specs of the machine the dashboard runs on."""
from __future__ import annotations

import os
import platform

from agent.dashboard import insights_disk


def _lines(path: str) -> list[str]:
    try:
        with open(path) as f:
            return f.read().splitlines()
    except OSError:
        return []


def _meminfo_bytes(lines: list[str], key: str) -> int | None:
    for line in lines:
        name, _, rest = line.partition(":")
        if name == key:
            parts = rest.split()
            return int(parts[0]) * 1024 if parts and parts[0].isdigit() else None
    return None


def read_machine(proc: str = "/proc") -> dict:
    """One read of the box's specs; `proc` is the proc filesystem's root."""
    model = next((line.partition(":")[2].strip() for line in _lines(f"{proc}/cpuinfo")
                  if line.startswith("model name")), None)
    mem = _lines(f"{proc}/meminfo")
    uptime = _lines(f"{proc}/uptime")
    try:
        up = int(float(uptime[0].split()[0])) if uptime else None
    except (IndexError, ValueError):
        up = None
    return {
        "cpu_count": os.cpu_count(),
        "model_name": model or None,
        "memory_total_bytes": _meminfo_bytes(mem, "MemTotal"),
        "swap_total_bytes": _meminfo_bytes(mem, "SwapTotal"),
        "filesystems": [{"mount": f["mount"], "size_bytes": f["size"]}
                        for f in insights_disk.read_filesystems(f"{proc}/mounts")],
        "hostname": platform.node() or None,
        "kernel_version": platform.release() or None,
        "uptime_seconds": up,
    }
