"""Nodes whose probe-node is out of date, grouped by the command that updates them: one Kubernetes cluster is one
command, however many machines it has. The server says which nodes and what to run (twin of app/compute/daemon_updates)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from probe.foundation.machine_name import get_machine_name

#: The fields that make two nodes one group.
_UPDATE_FIELDS = ("latest_version", "command", "token_command", "note")


def group_daemon_updates(nodes: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """`[{latest_version, command, token_command, note, cannot_show, machines: [{id, name, daemon_version}]}]`; empty when
    every node is current, or the server is older than this read. `command` is None for a version that failed on those
    machines: only `note` says anything then. `cannot_show`: what any of them is too old to send."""
    groups: dict[tuple, dict[str, Any]] = {}
    for node in nodes:
        update = node.get("daemon_update")
        if not isinstance(update, Mapping):
            continue
        fields = {name: update.get(name) for name in _UPDATE_FIELDS}
        group = groups.setdefault(tuple(fields.values()), {**fields, "cannot_show": [], "machines": []})
        group["cannot_show"] += [part for part in node.get("cannot_show") or () if part not in group["cannot_show"]]
        group["machines"].append({
            "id": node.get("id"),
            "name": get_machine_name(node),
            "daemon_version": node.get("daemon_version"),
        })
    return list(groups.values())
