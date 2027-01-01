"""One machine: what is free, the jobs on it now, how the last ones ended, what happened to it, and its health."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from probe.generated.metric_names import (
    HW_DISK_AVAILABLE_BYTES,
    HW_DISK_BUSY_PERCENT,
    HW_DISK_READ_BYTES_RATE,
    HW_DISK_USED_PERCENT,
    HW_DISK_WRITE_BYTES_RATE,
    HW_GPU_POWER_WATTS,
    HW_GPU_TEMP,
    HW_GPU_UTILIZATION,
    HW_JOB_CPU_CORES,
    HW_JOB_GPU_MEMORY_BYTES,
    HW_JOB_GPU_SHARE_PERCENT,
    HW_JOB_MEMORY_BYTES,
    HW_NET_DROPS_RATE,
    HW_NET_ERRORS_RATE,
    HW_NET_RECV_BYTES_RATE,
    HW_NET_SENT_BYTES_RATE,
)

from .readings import get_column
from .table import (
    NO_READING,
    Table,
    format_free_gpus,
    format_gib,
    format_indexes,
    format_of,
    format_percent,
    format_rate,
    format_reading,
    format_span,
    get_number,
)

RUNNING_COLUMNS = ["job", "run id", "owner", "GPUs", get_column(HW_JOB_GPU_MEMORY_BYTES), f"{get_column(HW_JOB_MEMORY_BYTES)} (of limit)",
                   get_column(HW_JOB_CPU_CORES), get_column(HW_JOB_GPU_SHARE_PERCENT), "running for", "pids"]
ENDED_COLUMNS = ["job", "run id", "how it ended", "peak VRAM", "peak RAM (of limit)", "ran for", "ended"]
EVENT_COLUMNS = ["when", "what happened"]
GPU_COLUMNS = ["GPU", get_column(HW_GPU_UTILIZATION), "free VRAM", get_column(HW_GPU_TEMP), get_column(HW_GPU_POWER_WATTS),
               "slowed in the last hour", "memory errors in 24 h"]
DISK_COLUMNS = ["disk", *map(get_column, (HW_DISK_USED_PERCENT, HW_DISK_AVAILABLE_BYTES, HW_DISK_READ_BYTES_RATE,
                                         HW_DISK_WRITE_BYTES_RATE, HW_DISK_BUSY_PERCENT))]
CARD_COLUMNS = ["network card", "type", get_column(HW_NET_RECV_BYTES_RATE), get_column(HW_NET_SENT_BYTES_RATE),
                f"{get_column(HW_NET_ERRORS_RATE)} in the last hour", get_column(HW_NET_DROPS_RATE)]
#: probe-node sends an Ethernet card's errors, and its traffic only as the machine's total.
NOT_PER_CARD = "Not per card"
#: The server stops counting here.
MAX_COUNT = 1000

FormatTime = Callable[[Any], Any]


@dataclass(frozen=True)
class MachineView:
    #: `(label, value)`: free GPUs, VRAM and RAM.
    free: list[tuple[str, str]]
    #: None: this machine's Probe, or this server, does not send it.
    running: Table | None
    ended: Table | None
    events: Table | None
    #: One sentence a part.
    health: dict[str, str] = field(default_factory=dict)
    gpus: Table | None = None
    disks: Table | None = None
    network_cards: Table | None = None
    #: Sentences: more rows than shown, what an old Probe cannot show, a right it lacks.
    notes: list[str] = field(default_factory=list)


def build_machine_view(machine: Mapping[str, Any], format_time: FormatTime) -> MachineView:
    """From `GET /v1/compute/machines/{id}`. `format_time`: an ISO time as this reader shows it."""
    hardware = machine.get("hardware") or {}
    return MachineView(
        free=_build_free(machine),
        running=_build_table(RUNNING_COLUMNS, machine.get("running_jobs"), _build_running_row),
        ended=_build_table(ENDED_COLUMNS, machine.get("ended_jobs"), lambda job: _build_ended_row(job, format_time)),
        events=_build_table(EVENT_COLUMNS, machine.get("events"), lambda event: [format_time(event.get("at")), event.get("text")]),
        health={
            label: part["summary"]
            for key, label in (("gpus", "GPUs"), ("memory", "CPU and memory"), ("disks", "disks"), ("network", "network"))
            if (part := hardware.get(key))
        },
        gpus=_build_table(GPU_COLUMNS, (hardware.get("gpus") or {}).get("gpus"), _build_gpu_row),
        disks=_build_table(DISK_COLUMNS, (hardware.get("disks") or {}).get("disks"), _build_disk_row),
        network_cards=_build_table(CARD_COLUMNS, (hardware.get("network") or {}).get("cards"), _build_card_row),
        notes=_build_notes(machine),
    )


def _build_table(columns: list[str], items: Sequence[Mapping[str, Any]] | None, build_row: Callable[..., list[Any]]) -> Table | None:
    return None if items is None else Table(columns, [build_row(item) for item in items])


def _build_free(machine: Mapping[str, Any]) -> list[tuple[str, str]]:
    room = machine.get("room")
    if not isinstance(room, Mapping):
        return []
    lowest = get_number(machine, "lowest_free_ram_bytes")
    return [
        ("free GPUs", format_free_gpus(room)),
        ("free VRAM", format_of(get_number(room, "free_vram_bytes"), get_number(room, "vram_bytes"))),
        ("most free on one GPU", format_gib(get_number(room, "largest_free_vram_bytes"))),
        ("free RAM", format_of(get_number(room, "free_ram_bytes"), get_number(room, "ram_bytes"))),
        ("lowest free RAM in the last hour", format_gib(lowest)),
    ]


def _build_running_row(job: Mapping[str, Any]) -> list[Any]:
    cores, limit = get_number(job, "cpu_cores"), get_number(job, "cpu_limit_cores")
    return [
        _get_job_name(job),
        (job.get("run") or {}).get("id"),
        job.get("owner_name"),
        format_indexes(job.get("gpu_indexes") or ()),
        format_gib(get_number(job, "gpu_memory_bytes")),
        format_of(get_number(job, "memory_bytes"), get_number(job, "memory_limit_bytes")),
        NO_READING if cores is None else f"{cores:.1f}" + (f" of {limit:g}" if limit is not None else ""),
        format_percent(get_number(job, "gpu_share_percent"), is_estimated=bool(job.get("is_gpu_share_estimated"))),
        format_span(get_number(job, "duration_seconds")),
        ", ".join(map(str, job.get("gpu_pids") or ())) or None,
    ]


def _build_ended_row(job: Mapping[str, Any], format_time: FormatTime) -> list[Any]:
    peak = format_gib(get_number(job, "gpu_memory_peak_bytes"))
    return [
        _get_job_name(job),
        (job.get("run") or {}).get("id"),
        (job.get("end") or {}).get("text"),
        f"{peak} (estimated)" if job.get("is_gpu_memory_peak_estimated") and peak != NO_READING else peak,
        format_of(get_number(job, "memory_peak_bytes"), get_number(job, "memory_limit_bytes")),
        format_span(get_number(job, "duration_seconds")),
        format_time(job.get("ended_at")),
    ]


def _get_job_name(job: Mapping[str, Any]) -> str:
    """A run is its name; anything else says what it is on the machine too."""
    name = str(job.get("name") or "-")
    return name if job.get("run") or not job.get("program") else f"{name}, {job['program']}"


def _build_gpu_row(gpu: Mapping[str, Any]) -> list[Any]:
    return [
        gpu.get("index"),
        format_percent(get_number(gpu, "utilization_percent")),
        format_gib(get_number(gpu, "free_vram_bytes")),
        format_reading(get_number(gpu, "temperature_c"), HW_GPU_TEMP),
        format_reading(get_number(gpu, "power_watts"), HW_GPU_POWER_WATTS),
        gpu.get("slowed"),
        gpu.get("memory_errors"),
    ]


def _build_disk_row(disk: Mapping[str, Any]) -> list[Any]:
    return [
        disk.get("mount"),
        format_percent(get_number(disk, "used_percent")),
        format_of(get_number(disk, "available_bytes"), get_number(disk, "size_bytes")),
        format_rate(get_number(disk, "read_bytes_per_second")),
        format_rate(get_number(disk, "write_bytes_per_second")),
        format_percent(get_number(disk, "busy_percent")),
    ]


def _build_card_row(card: Mapping[str, Any]) -> list[Any]:
    return [
        card.get("name"),
        card.get("kind"),
        _format_card_rate(card, "received_bytes_per_second"),
        _format_card_rate(card, "sent_bytes_per_second"),
        format_count(get_number(card, "error_count")),
        _format_dropped(card),
    ]


def _format_card_rate(card: Mapping[str, Any], field: str) -> str:
    """Ethernet traffic is read for the whole machine only: the summary has it (twin: the page's `health.tsx`)."""
    rate = get_number(card, field)
    return NOT_PER_CARD if rate is None and card.get("kind") == "Ethernet" else format_rate(rate)


def _format_dropped(card: Mapping[str, Any]) -> int | str:
    """Only an Ethernet card counts what it drops."""
    dropped = get_number(card, "dropped_count")
    return "–" if dropped is None and card.get("kind") != "Ethernet" else format_count(dropped)


def format_count(value: float | None) -> int | str:
    return NO_READING if value is None else int(value)


def is_quiet(machine: Mapping[str, Any]) -> bool:
    """It does not report now, and the server says so (an older one leaves `room` out)."""
    return "room" in machine and machine["room"] is None


def _build_notes(machine: Mapping[str, Any]) -> list[str]:
    notes = [note] if (note := (machine.get("room") or {}).get("free_ram_note")) else []
    if is_quiet(machine):
        notes.append("It is not reporting, so what runs there and what is free are unknown.")
    cannot_show = machine.get("cannot_show")
    if cannot_show and not machine.get("daemon_update"):  # with an update, the update says it
        notes.append(f"Probe is out of date here, so it {describe_missing(cannot_show)}.")
    elif not cannot_show and "ended_jobs" in machine and machine["ended_jobs"] is None:
        notes.append("Probe on this machine doesn't send how jobs ended.")
    notes += [
        f"Probe may not read `{right.get('right')}` here, so {right.get('hides')} can't be shown: {right.get('fix') or 'update its Helm chart'}."
        for right in machine.get("missing_rights") or ()
    ]
    for key, count_key, noun in (("ended_jobs", "ended_job_count", "ended jobs"), ("events", "event_count", "events")):
        shown, total = len(machine.get(key) or ()), machine.get(count_key) or 0
        if total > shown:
            notes.append(f"The newest {shown} of {total}{'+' if total >= MAX_COUNT else ''} {noun}.")
    return notes


def describe_missing(readings: Sequence[str]) -> str:
    """`can't show RAM per job, how jobs ended, disks and GPU health`"""
    return "can't show " + " and ".join(part for part in (", ".join(readings[:-1]), readings[-1]) if part)
