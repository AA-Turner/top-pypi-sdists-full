"""Classify capacity failures without treating them as Harbor trial failures."""

import re
from pathlib import Path

WAIT_REASONS = frozenset({"nodes", "quota", "reserved", "builder", "waiting_for_provider"})


class CapacityWait(RuntimeError):
    pass


def shortage(status):
    for condition in status.get("conditions", []):
        if (condition.get("type") == "PodScheduled"
                and condition.get("reason") == "Unschedulable"
                and re.search(r"Insufficient (cpu|memory|ephemeral-storage)\b",
                              condition.get("message", ""))):
            return "nodes"
    return None


def check_wait(output):
    marker = Path(output) / "capacity-wait"
    if marker.is_file():
        reason = marker.read_text()
        if reason in WAIT_REASONS and not (marker.parent / "agent-started").exists():
            raise CapacityWait(reason)
        return reason
    return None
