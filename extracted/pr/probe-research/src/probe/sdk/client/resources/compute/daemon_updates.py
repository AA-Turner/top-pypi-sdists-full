"""Machines whose probe-node is out of date, grouped by the command that updates them: one Kubernetes cluster is one
command, however many machines it has. The server says which machines and what to run (twin of app/compute/daemon_updates)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from probe.foundation.machine_name import get_machine_name

#: What an older server, which sends no title, always meant.
PROBE_IS_OLD = "Probe is out of date"
#: The fields that make two machines one group.
_UPDATE_FIELDS = ("title", "latest_version", "command", "token_command", "note")


def group_daemon_updates(machines: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """`[{title, latest_version, command, token_command, note, cannot_show, machines: [{id, name, daemon_version}]}]`; empty when
    every machine is current, or the server is older than this read. `command` is None for a version that failed on those
    machines: only `note` says anything then. `cannot_show`: what any of them is too old to send."""
    groups: dict[tuple, dict[str, Any]] = {}
    for machine in machines:
        update = machine.get("daemon_update")
        if not isinstance(update, Mapping):
            continue
        fields = {name: update.get(name) for name in _UPDATE_FIELDS}
        fields["title"] = fields["title"] or PROBE_IS_OLD
        group = groups.setdefault(tuple(fields.values()), {**fields, "cannot_show": [], "machines": []})
        group["cannot_show"] += [part for part in machine.get("cannot_show") or () if part not in group["cannot_show"]]
        group["machines"].append({
            "id": machine.get("id"),
            "name": get_machine_name(machine),
            "daemon_version": machine.get("daemon_version"),
        })
    return list(groups.values())
