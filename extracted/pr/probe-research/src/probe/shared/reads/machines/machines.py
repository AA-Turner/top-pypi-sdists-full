"""Which machine has room: one row a machine."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ....foundation.machine_name import get_machine_name
from .table import NO_READING, Table, format_free_gpus, get_number, to_gib

FLEET_COLUMNS = [
    "machine",
    "state",
    "free GPUs",
    "free VRAM GiB",
    "most free on one GPU GiB",
    "free RAM GiB",
]
ACTIVE = "active"


@dataclass(frozen=True)
class FleetView:
    table: Table
    #: What is the same on every machine (`{"GPUs": "8x H100 80GB HBM3"}`), said once.
    same_for_all: dict[str, str] = field(default_factory=dict)
    #: Why a machine's number is left out.
    notes: list[str] = field(default_factory=list)


def find_nodes(nodes: Iterable[Mapping[str, Any]], ref: str) -> list[Mapping[str, Any]]:
    """The machines `ref` names: an id, a hostname, a key or the name given in the dashboard."""
    nodes = list(nodes)
    names = ("id", "display_name", "hostname", "node_key")
    return [node for node in nodes if ref in [node.get(name) for name in names]]


def build_fleet_view(nodes: Sequence[Mapping[str, Any]]) -> FleetView:
    """In the order given. A name two machines share is followed by the id."""
    shared = {name for name, count in Counter(map(get_machine_name, nodes)).items() if count > 1}
    names = [f"{name} {node.get('id')}" if (name := get_machine_name(node)) in shared else name for node in nodes]
    facts = {"GPUs": [get_gpus(node) for node in nodes], "cluster": [get_cluster_name(node) or "-" for node in nodes]}
    same = {label: values[0] for label, values in facts.items() if len(set(values)) == 1 and values[0] != "-"}
    varied = {label: values for label, values in facts.items() if len(set(values)) > 1}
    rows = [
        [name, *(values[index] for values in varied.values()), get_state(node), *_build_room_cells(node)]
        for index, (name, node) in enumerate(zip(names, nodes))
    ]
    by_note: dict[str, list[str]] = {}
    for name, node in zip(names, nodes):
        if note := (node.get("room") or {}).get("free_ram_note"):
            by_note.setdefault(note, []).append(name)
    return FleetView(
        Table([FLEET_COLUMNS[0], *varied, *FLEET_COLUMNS[1:]], rows),
        same,
        [f"{', '.join(machines)}: {note}" for note, machines in by_note.items()],
    )


def _build_room_cells(node: Mapping[str, Any]) -> list[Any]:
    room = node.get("room")
    if not isinstance(room, Mapping):
        return [NO_READING] * 4
    return [
        format_free_gpus(room),
        *(to_gib(get_number(room, key)) for key in ("free_vram_bytes", "largest_free_vram_bytes", "free_ram_bytes")),
    ]


def get_state(node: Mapping[str, Any]) -> str:
    """The machine's state; `active, held` when its scheduler puts no new work on it."""
    state = str(node.get("state") or "-")
    return f"{state}, held" if node.get("held") else state


def get_cluster_name(node: Mapping[str, Any]) -> str | None:
    cluster = node.get("cluster")
    if isinstance(cluster, Mapping):
        return cluster.get("name") or cluster.get("id")
    return cluster or None


def get_short_model(model: Any) -> str:
    return str(model or "GPU").removeprefix("NVIDIA ")


def get_gpus(node: Mapping[str, Any]) -> str:
    """`8x H100 80GB HBM3`: whole GPUs, not their MIG slices."""
    gpus = [gpu for gpu in node.get("gpus") or () if isinstance(gpu, Mapping)]
    uuids = {gpu.get("gpu_uuid") for gpu in gpus}
    models = Counter(get_short_model(gpu.get("model")) for gpu in gpus if gpu.get("mig_parent_uuid") not in uuids - {None})
    return " + ".join(f"{count}x {model}" for model, count in models.items()) or "-"


def get_run_label(work: Mapping[str, Any]) -> str:
    """The run of a process on a GPU (else its id); `private run` when the server withheld it; `Ray job <id>` for a Ray
    worker no run matched; `untracked` when no run matched."""
    if work.get("is_redacted"):
        return "private run"
    run = work.get("run_name") or work.get("run_id")
    if run:
        return str(run)
    ray_job = work.get("ray_submission_id") or work.get("ray_job_id")
    if ray_job:
        return f"Ray job {ray_job}"
    owner = work.get("owner_name")
    return f"untracked ({owner})" if owner else "untracked"
