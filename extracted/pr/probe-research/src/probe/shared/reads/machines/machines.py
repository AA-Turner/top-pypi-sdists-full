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


def find_machines(machines: Iterable[Mapping[str, Any]], ref: str) -> list[Mapping[str, Any]]:
    """The machines `ref` names: an id, a hostname, a key or the name given in the dashboard."""
    machines = list(machines)
    names = ("id", "display_name", "hostname", "machine_key")
    return [machine for machine in machines if ref in [machine.get(name) for name in names]]


def build_fleet_view(machines: Sequence[Mapping[str, Any]]) -> FleetView:
    """In the order given. A name two machines share is followed by the id."""
    shared = {name for name, count in Counter(map(get_machine_name, machines)).items() if count > 1}
    names = [f"{name} {machine.get('id')}" if (name := get_machine_name(machine)) in shared else name for machine in machines]
    facts = {"GPUs": [get_gpus(machine) for machine in machines], "cluster": [get_cluster_name(machine) or "-" for machine in machines]}
    same = {label: values[0] for label, values in facts.items() if len(set(values)) == 1 and values[0] != "-"}
    varied = {label: values for label, values in facts.items() if len(set(values)) > 1}
    rows = [
        [name, *(values[index] for values in varied.values()), get_state(machine), *_build_room_cells(machine)]
        for index, (name, machine) in enumerate(zip(names, machines))
    ]
    by_note: dict[str, list[str]] = {}
    for name, machine in zip(names, machines):
        if note := (machine.get("room") or {}).get("free_ram_note"):
            by_note.setdefault(note, []).append(name)
    return FleetView(
        Table([FLEET_COLUMNS[0], *varied, *FLEET_COLUMNS[1:]], rows),
        same,
        [f"{', '.join(machines)}: {note}" for note, machines in by_note.items()],
    )


def _build_room_cells(machine: Mapping[str, Any]) -> list[Any]:
    room = machine.get("room")
    if not isinstance(room, Mapping):
        return [NO_READING] * 4
    return [
        format_free_gpus(room),
        *(to_gib(get_number(room, key)) for key in ("free_vram_bytes", "largest_free_vram_bytes", "free_ram_bytes")),
    ]


def get_state(machine: Mapping[str, Any]) -> str:
    """The machine's state; `active, held` when its scheduler puts no new work on it."""
    state = str(machine.get("state") or "-")
    return f"{state}, held" if machine.get("held") else state


def get_cluster_name(machine: Mapping[str, Any]) -> str | None:
    cluster = machine.get("cluster")
    if isinstance(cluster, Mapping):
        return cluster.get("name") or cluster.get("id")
    return cluster or None


def get_short_model(model: Any) -> str:
    return str(model or "GPU").removeprefix("NVIDIA ")


def get_gpus(machine: Mapping[str, Any]) -> str:
    """`8x H100 80GB HBM3`: whole GPUs, not their MIG slices."""
    gpus = [gpu for gpu in machine.get("gpus") or () if isinstance(gpu, Mapping)]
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
