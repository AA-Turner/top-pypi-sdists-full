"""The Overseer's ``box_status`` tool: the health of the box reflect runs on.

Read only: nothing is killed, paused or restarted. Figures come from
``/proc``, ``os.getloadavg``, ``shutil.disk_usage``, the dispatcher's
load gate and load pause (``agent.runtime.lib``) and the same walk
``running_wakes`` reads. Processes are named by the first word of their
``comm`` only: full command lines can carry tokens and are never read.
"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path
from typing import Optional

from agent.runtime.lib import load_gate, load_pause

#: Seconds between the two /proc/stat readings CPU use is taken from.
SAMPLE_S = 0.3
#: The dispatcher writes the gate state every tick (60 s); older is stale.
GATE_FRESH_S = 180
TOP_PROCESSES = 3
DISKS = (("/", "the system disk"), ("/mnt/ext", "the data disk"))
#: Stolen CPU below this share is not worth saying.
STEAL_SAID_PERCENT = 5
#: Swap below this is not worth saying.
SWAP_SAID_BYTES = 100 * 1024 ** 2
GB = 1024 ** 3


# ── reading ──────────────────────────────────────────────────────────

def _cpu_ticks() -> Optional[tuple[int, int, int]]:
    """(total, busy, stolen) ticks of all cores, from /proc/stat."""
    try:
        with open("/proc/stat", encoding="ascii") as fh:
            vals = [int(v) for v in fh.readline().split()[1:9]]
        total = sum(vals)
        idle, iowait = vals[3], vals[4]
        steal = vals[7] if len(vals) > 7 else 0
        return total, total - idle - iowait - steal, steal
    except (OSError, ValueError, IndexError):
        return None


def _short_name(comm: str) -> str:
    """One word with no path or arguments: 'npm exec x' is 'npm'."""
    words = comm.split()
    if not words:
        return "unnamed"
    first = words[0]
    first = os.path.basename(first) if first.startswith("/") else first.split("/")[0]
    return re.sub(r"[^A-Za-z0-9._+-]", "", first) or "unnamed"


def _process_ticks() -> dict[str, tuple[str, int]]:
    """{pid: (short name, CPU ticks used so far)} of every process."""
    out: dict[str, tuple[str, int]] = {}
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return out
    for pid in pids:
        try:
            with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as fh:
                line = fh.read()
            comm = line[line.index("(") + 1:line.rindex(")")]
            rest = line[line.rindex(")") + 2:].split()
            out[pid] = (_short_name(comm), int(rest[11]) + int(rest[12]))
        except (OSError, ValueError, IndexError):
            continue  # the process ended while it was read
    return out


def _cpu(processes: bool) -> dict:
    """CPU use over SAMPLE_S, and the busiest processes when asked."""
    before = _cpu_ticks()
    procs_before = _process_ticks() if processes else {}
    time.sleep(SAMPLE_S)
    procs_after = _process_ticks() if processes else {}
    after = _cpu_ticks()
    out: dict = {"cpu_percent": None, "steal_percent": None}
    if before is None or after is None or after[0] <= before[0]:
        return out
    total = after[0] - before[0]
    share = lambda ticks: max(0, min(100, round(100 * ticks / total)))  # noqa: E731
    out["cpu_percent"] = share(after[1] - before[1])
    out["steal_percent"] = share(after[2] - before[2])
    if processes:
        by_name: dict[str, int] = {}
        for pid, (name, ticks) in procs_after.items():
            if pid in procs_before:
                by_name[name] = by_name.get(name, 0) + ticks - procs_before[pid][1]
        top = sorted(by_name.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_PROCESSES]
        out["processes"] = [{"name": n, "percent": share(t)} for n, t in top if share(t) > 0]
    return out


def _memory() -> tuple[Optional[dict], Optional[dict]]:
    """(memory, swap) in bytes, from /proc/meminfo."""
    try:
        info = {}
        with open("/proc/meminfo", encoding="ascii") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                info[key] = int(rest.split()[0]) * 1024
        total, available = info["MemTotal"], info["MemAvailable"]
    except (OSError, ValueError, KeyError, IndexError):
        return None, None
    swap_total = info.get("SwapTotal", 0)
    return ({"total": total, "used": total - available, "available": available},
            {"total": swap_total, "used": swap_total - info.get("SwapFree", 0)})


def _disks() -> dict:
    out = {}
    for path, _said in DISKS:
        try:
            use = shutil.disk_usage(path)
        except OSError:
            continue
        # The percent df shows: of what an ordinary user can use.
        out[path] = {"total": use.total, "free": use.free,
                     "percent": round(100 * use.used / max(1, use.used + use.free))}
    return out


def load_gate_state(root: Path, load: Optional[float] = None,
                    now: Optional[float] = None) -> Optional[dict]:
    """{held, threshold, load} for the load now, which is what the next
    dispatcher tick acts on. The threshold is the one the dispatcher
    recorded on its last tick (its environment may override the
    module's default), else the module's when that record is stale."""
    now = time.time() if now is None else now
    state = load_gate.read_state(Path(root))
    at = state.get("at")
    fresh = isinstance(at, (int, float)) and now - at <= GATE_FRESH_S
    threshold = state.get("threshold") if fresh else None
    reading = load_gate.evaluate(load, root=Path(root))
    if reading is None:
        return None
    if isinstance(threshold, (int, float)):
        reading = load_gate.LoadReading(load=reading.load, threshold=float(threshold))
    return {"held": reading.held, "threshold": reading.threshold,
            "load": round(reading.load, 2)}


def _running_wakes(root: Path) -> Optional[int]:
    from agent.cli.ops.wake import list_running_wakes  # noqa: PLC0415
    try:
        return len(list_running_wakes(Path(root) / "agent" / "runtime" / "tracks"))
    except OSError:
        return None


def read(root: Path, processes: bool = False) -> dict:
    """Every figure ``answer`` speaks from."""
    try:
        load = [round(v, 2) for v in os.getloadavg()]
    except (OSError, AttributeError):
        load = None
    cpu = _cpu(processes)
    memory, swap = _memory()
    return {"load": load, "cores": os.cpu_count() or 1, **cpu,
            "memory": memory, "swap": swap, "disks": _disks(),
            "load_gate": load_gate_state(root, load[0] if load else None),
            "running_wakes": _running_wakes(root),
            # Wakes the dispatcher has stopped until the load falls.
            "paused_wakes": len(load_pause.read_state(Path(root)).get("paused") or [])}


# ── the spoken answer ────────────────────────────────────────────────

def _num(value: float) -> str:
    """13.6, 9, 12: one decimal, dropped when it is zero."""
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def _and(parts: list[str]) -> str:
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _cpu_clause(r: dict) -> str:
    parts = []
    if r.get("cpu_percent") is not None:
        busy = f"CPU is {r['cpu_percent']} percent busy"
        if (r.get("steal_percent") or 0) >= STEAL_SAID_PERCENT:
            busy += f" with another {r['steal_percent']} percent taken by the host"
        parts.append(busy)
    if r.get("load"):
        one, five, fifteen = (_num(v) for v in r["load"])
        parts.append(f"load is {one}, {five} and {fifteen} over 1, 5 and 15 "
                     f"minutes on {r['cores']} cores")
    return _and(parts) if parts else "CPU and load could not be read"


def _room_clause(r: dict) -> str:
    parts = []
    mem = r.get("memory")
    if mem:
        said = (f"memory is {_num(round(mem['used'] / GB))} of "
                f"{_num(round(mem['total'] / GB))} gigabytes used")
        swap = (r.get("swap") or {}).get("used") or 0
        if swap >= SWAP_SAID_BYTES:
            said += f" plus {_num(swap / GB)} gigabytes of swap"
        parts.append(said)
    else:
        parts.append("memory could not be read")
    for path, said in DISKS:
        disk = (r.get("disks") or {}).get(path)
        if disk:
            parts.append(f"{said} is {disk['percent']} percent full")
    return _and(parts)


def _wake_sentence(r: dict) -> str:
    n = r.get("running_wakes")
    wakes = ("" if n is None else
             f"{n} wake{'' if n == 1 else 's'} {'is' if n == 1 else 'are'} running")
    paused = r.get("paused_wakes")
    if paused:
        those = "of them paused" if wakes else f"wake{'' if paused == 1 else 's'} paused"
        wakes = f"{wakes}, {paused} {those} because of load" if wakes else f"{paused} {those} because of load"
    gate = r.get("load_gate")
    if not gate or gate.get("threshold") is None:
        held = "the load gate could not be read"
    elif gate["held"]:
        held = ("new wakes are being held because the load is above "
                f"{_num(gate['threshold'])}")
    else:
        held = ("the load gate, which holds new wakes above a load of "
                f"{_num(gate['threshold'])}, is not holding them")
    said = f"{wakes}, and {held}" if wakes else held
    return said[0].upper() + said[1:] + "."


def answer(reading: dict) -> dict:
    """``reading`` plus ``text``: one or two plain sentences. When the
    reading has processes, the second sentence names them instead."""
    cpu = _cpu_clause(reading)
    top = reading.get("processes")
    if top is None:
        first = f"{cpu}; {_room_clause(reading)}."
        second = _wake_sentence(reading)
    else:
        first = f"{cpu}."
        if top:
            named = _and([f"{p['name']} at {p['percent']} percent" for p in top])
            second = f"The busiest processes by share of the box's CPU are {named}."
        else:
            second = "No process is using a noticeable share of the CPU."
    return {"text": f"{first[0].upper()}{first[1:]} {second}", **reading}


def _wanted(value) -> bool:
    """The processes argument, which a provider may send as a string."""
    return str(value).strip().lower() in ("true", "1", "yes")


def for_user(root: Path, user: str = "", processes=False) -> dict:
    """``answer`` for this box now. ``user`` is unused: the box's figures
    are the same for everyone."""
    return answer(read(root, _wanted(processes)))
