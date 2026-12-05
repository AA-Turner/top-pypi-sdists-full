# SPDX-License-Identifier: Apache-2.0
"Memory-aware worker pool for compiling kernel variants concurrently."

from __future__ import annotations

import contextlib
import logging
import os
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

#: Peak resident set of one variant's nvcc toolchain, bytes — the ``cicc``
#: stage dominates it, and N workers cost N times it, so it is the divisor of
#: the RAM budget in :func:`plan_bake_workers`
#: (``test_memory_budget_binds_before_cores`` in
#: tests/kernels/test_parallel_bake.py pins that arithmetic). Changing it
#: means re-measuring one nvcc invocation's peak RSS on the decode kernel.
_PER_WORKER_RSS_BYTES = 2816 * 1024 * 1024

#: Fraction of available memory the pool may commit. The remainder absorbs the
#: parent process, the page cache the compiler churns, and anything else
#: sharing the cgroup.
_RAM_HEADROOM = 0.7

#: Hard ceiling on workers regardless of how much RAM or CPU is free.
_DEFAULT_MAX_WORKERS = 4


#: Pool threads when the caller admits every compile itself (see
#: :func:`admit_compiles_externally`); 0 when it does not.
_ADMITTED_LOOKUPS = 0


def admit_compiles_externally(lookups: int) -> None:
    """Size pools by look-ups, not compiles: the caller now admits each compile itself.

    The memory budget in :func:`plan_bake_workers` prices every task as one
    nvcc. Most tasks of a warm or sharded bake are fleet-share look-ups that
    wait on NFS and hold no compiler, so that price held a 12-vCPU builder to
    ~4 threads and one busy core (served-kernel-compile, 2026-12-04: 3 h a
    shard). A caller whose every compile already passes its own memory
    admission (scripts/ci/tkv_bake_memory.py's ``MemoryGate`` wraps nvcc) calls
    this, and each pool then runs up to ``lookups`` threads. ``TKV_BAKE_JOBS``
    still wins; 0 restores the default.
    """
    global _ADMITTED_LOOKUPS
    _ADMITTED_LOOKUPS = max(0, int(lookups))


@dataclass(frozen=True)
class BakePlan:
    """Resolved worker count plus the inputs that produced it."""

    workers: int
    reason: str
    available_bytes: int | None
    cpu_budget: int
    ram_budget: int
    tasks: int

    @property
    def parallel(self) -> bool:
        return self.workers > 1

    def describe(self) -> str:
        avail = (
            f"{self.available_bytes / (1 << 30):.1f}GiB"
            if self.available_bytes is not None
            else "unknown"
        )
        return (
            f"{self.workers} worker(s) for {self.tasks} variant(s) "
            f"[{self.reason}; avail={avail} ram_cap={self.ram_budget} "
            f"cpu_cap={self.cpu_budget} "
            f"per_worker={_PER_WORKER_RSS_BYTES / (1 << 30):.1f}GiB]"
        )


def _read_int(path: str) -> int | None:
    try:
        with open(path) as f:
            raw = f.read().strip()
    except OSError:
        return None
    if raw in ("max", "-1", ""):
        return None
    try:
        v = int(raw)
    except ValueError:
        return None
    # cgroup v1 writes a sentinel near 2**63 to mean "unlimited".
    return None if v <= 0 or v > (1 << 62) else v


def _cgroup_available_bytes() -> int | None:
    """Headroom inside this process's memory cgroup, or None if unlimited."""
    for limit_path, usage_path in (
        ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current"),
        (
            "/sys/fs/cgroup/memory/memory.limit_in_bytes",
            "/sys/fs/cgroup/memory/memory.usage_in_bytes",
        ),
    ):
        limit = _read_int(limit_path)
        if limit is None:
            continue
        usage = _read_int(usage_path) or 0
        return max(0, limit - usage)
    return None


def _meminfo_available_bytes() -> int | None:
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def available_memory_bytes() -> int | None:
    "Determine realistically available memory, preferring cgroup limits; return None if unknown."
    cg = _cgroup_available_bytes()
    mi = _meminfo_available_bytes()
    if cg is not None and mi is not None:
        return min(cg, mi)
    return cg if cg is not None else mi


def usable_cpus() -> int:
    """CPUs this process may run on, honouring affinity and a cgroup quota."""
    try:
        n = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        n = os.cpu_count() or 1
    try:
        with open("/sys/fs/cgroup/cpu.max") as f:
            quota, period = f.read().split()[:2]
        if quota != "max":
            n = min(n, max(1, round(int(quota) / int(period))))
    except (OSError, ValueError, ZeroDivisionError, IndexError):
        pass
    return max(1, n)


def _load_average() -> float:
    try:
        return os.getloadavg()[0]
    except (AttributeError, OSError):
        return 0.0


#: A reservation whose heartbeat is older than this is a bake that died.
_RESERVATION_STALE_S = 180.0
#: How often a running bake refreshes its reservation.
_RESERVATION_HEARTBEAT_S = 30.0


def _fair_share_floor(cores: int) -> int:
    "Return the minimum worker count for a fair-share bake."
    return max(2, cores // 8)


def _own_reservation_name() -> str:
    import socket

    return f"{socket.gethostname()}-{os.getpid()}-{threading.get_ident()}.bake"


def peer_reservations(directory: str) -> list[int] | None:
    "Return worker counts for live peer bake reservations, or None if unreadable."
    try:
        names = os.listdir(directory)
    except OSError:
        return None
    mine = _own_reservation_name()
    now = time.time()
    workers: list[int] = []
    for name in names:
        if not name.endswith(".bake") or name == mine:
            continue
        path = os.path.join(directory, name)
        try:
            if now - os.stat(path).st_mtime > _RESERVATION_STALE_S:
                continue
            with open(path) as fh:
                text = fh.read().strip()
        except OSError:
            continue
        workers.append(int(text) if text.isdigit() else 1)
    return workers


def live_reservations(directory: str) -> int | None:
    """How many other bakes on this host are live (see :func:`peer_reservations`)."""
    peers = peer_reservations(directory)
    return None if peers is None else len(peers)


#: A box's TOTAL load (its own work plus every bake) is kept at or under this
#: fraction of its cores: the build hosts are production machines lending
#: spare CPU (user rule, 2026-10-02).
_HOST_LOAD_CEILING = 0.75


def _host_room(peer_workers: list[int]) -> int:
    "Return workers this bake may add within the host load ceiling."
    host_cores = os.cpu_count() or 1
    ceiling = int(host_cores * _HOST_LOAD_CEILING)
    reserved = sum(peer_workers)
    non_bake = max(0.0, _load_average() - reserved)
    return int(ceiling - non_bake - reserved)


class _Reservation:
    "Manage this bake's heartbeat reservation in the host reservation directory."

    def __init__(self, directory: str, workers: int) -> None:
        self.path = os.path.join(directory, _own_reservation_name())
        self.workers = workers
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _touch(self) -> None:
        try:
            with open(self.path, "w") as fh:
                fh.write(f"{self.workers}\n")
        except OSError:
            pass

    def __enter__(self) -> _Reservation:
        self._touch()

        def beat() -> None:
            while not self._stop.wait(_RESERVATION_HEARTBEAT_S):
                self._touch()

        self._thread = threading.Thread(target=beat, name="tkv-bake-reservation", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        with contextlib.suppress(OSError):
            os.unlink(self.path)


def plan_bake_workers(n_tasks: int) -> BakePlan:
    """Choose a worker count for ``n_tasks`` independent kernel compiles."""
    from tkv.config import tkv_flags

    flags = tkv_flags()
    hard_cap = max(1, int(flags.bake_max_workers or _DEFAULT_MAX_WORKERS))

    if n_tasks <= 1:
        return BakePlan(1, "single variant", None, 1, 1, n_tasks)

    avail = available_memory_bytes()
    ram_budget = (
        max(1, int(avail * _RAM_HEADROOM // _PER_WORKER_RSS_BYTES)) if avail is not None else 1
    )
    if avail is None:
        # Cannot size the memory budget => refuse to fan out. Under-using the
        # machine costs boot latency; over-using it costs an OOM kill.
        return BakePlan(1, "available memory unknown", None, 1, 1, n_tasks)

    cores = usable_cpus()
    peers = peer_reservations(flags.bake_reservation_dir) if flags.bake_reservation_dir else None
    if peers is not None:
        # Co-tenant bakes on this host announce themselves; take a fair share
        # of the cores among them (never less than the floor), and never more
        # than keeps the host's total load under its ceiling: then 1 worker,
        # so a fill on a busy box crawls rather than stopping. Re-planned per
        # group, so a bake that started alone shrinks when others arrive or
        # the host's own load rises.
        fair = max(_fair_share_floor(cores), cores // (len(peers) + 1))
        cpu_budget = max(1, min(fair, _host_room(peers)))
    else:
        free_cores = cores - _load_average()
        cpu_budget = max(1, int(free_cores * max(0.0, float(flags.bake_cpu_share))))

    explicit = int(flags.bake_jobs or 0)
    if explicit > 0:
        workers = max(1, min(explicit, n_tasks))
        return BakePlan(workers, "TKV_BAKE_JOBS", avail, cpu_budget, ram_budget, n_tasks)
    if _ADMITTED_LOOKUPS > 0:
        workers = max(1, min(_ADMITTED_LOOKUPS, n_tasks))
        return BakePlan(
            workers, "compiles admitted by the caller", avail, cpu_budget, ram_budget, n_tasks
        )

    workers = max(1, min(hard_cap, ram_budget, cpu_budget, n_tasks))
    if workers == 1:
        reason = "memory-bound" if ram_budget <= cpu_budget else "cpu/load-bound"
    elif workers == ram_budget:
        reason = "memory-bound"
    elif workers == cpu_budget:
        reason = "cpu/load-bound"
    elif workers == n_tasks:
        reason = "variant-bound"
    else:
        reason = "at ceiling"
    return BakePlan(workers, reason, avail, cpu_budget, ram_budget, n_tasks)


def parse_shard(spec: str) -> tuple[int, int] | None:
    "Parse an I/N shard specification; return None if empty and raise if malformed."
    spec = (spec or "").strip()
    if not spec:
        return None
    try:
        i_s, n_s = spec.split("/")
        i, n = int(i_s), int(n_s)
    except ValueError:
        raise ValueError(f"TKV_BAKE_SHARD={spec!r} is not I/N") from None
    if not 1 <= i <= n:
        raise ValueError(f"TKV_BAKE_SHARD={spec!r}: need 1 <= I <= N")
    return i, n


def shard_tasks(tasks: Sequence[T], label: str = "bake") -> list[T]:
    "Return the configured shard of tasks."
    from tkv.config import tkv_flags

    shard = parse_shard(tkv_flags().bake_shard)
    if shard is None:
        return list(tasks)
    i, n = shard
    mine = list(tasks[i - 1 :: n])
    logger.debug("[tkv %s] slice %d/%d: %d of %d variant(s)", label, i, n, len(mine), len(tasks))
    return mine


def run_bake_tasks(
    tasks: Sequence[Callable[[], T]],
    *,
    label: str = "bake",
    plan: BakePlan | None = None,
) -> list[T]:
    "Run independent compile tasks concurrently when affordable, returning results in submission order."
    tasks = shard_tasks(tasks, label)
    if not tasks:
        return []
    plan = plan or plan_bake_workers(len(tasks))
    from tkv.config import tkv_flags

    reservation_dir = tkv_flags().bake_reservation_dir
    with (
        _Reservation(reservation_dir, plan.workers) if reservation_dir else contextlib.nullcontext()
    ):
        return _run_planned(tasks, plan, label)


def _run_planned(tasks: Sequence[Callable[[], T]], plan: BakePlan, label: str) -> list[T]:
    n = len(tasks)
    t0 = time.monotonic()
    logger.debug("[tkv %s] %s", label, plan.describe())

    def _tick(done: int) -> None:
        logger.debug(
            "[tkv %s] %d/%d tasks finished (%.1fs elapsed)", label, done, n, time.monotonic() - t0
        )

    def _run_serial() -> list[T]:
        results = []
        for fn in tasks:
            results.append(fn())
            _tick(len(results))
        return results

    if not plan.parallel:
        return _run_serial()

    # Patch the FileBaton once up front rather than racing N threads to do it.
    try:
        from tkv.kernels._jit_baton import install_bounded_jit_baton

        install_bounded_jit_baton()
    except Exception:  # noqa: BLE001 — torch absent; the compile itself will report
        logger.debug("[tkv %s] JIT baton not installed", label, exc_info=True)

    from concurrent.futures import ThreadPoolExecutor

    try:
        pool = ThreadPoolExecutor(max_workers=plan.workers, thread_name_prefix=f"tkv-{label}")
    except (OSError, RuntimeError) as e:
        # Thread creation refused (RLIMIT_NPROC, cgroup pids.max). Compiling
        # slowly beats not booting. Only pool CREATION is guarded here — an
        # exception raised BY a compile must propagate, never be retried
        # serially.
        logger.warning("[tkv %s] pool unavailable (%s) — falling back to serial", label, e)
        return _run_serial()

    with pool:
        futures = [pool.submit(fn) for fn in tasks]
        completed = 0
        completed_lock = threading.Lock()

        def _on_done(_fut: object) -> None:
            nonlocal completed
            with completed_lock:
                completed += 1
                done = completed
            _tick(done)

        for f in futures:
            f.add_done_callback(_on_done)
        return [f.result() for f in futures]


@dataclass(frozen=True)
class BakeOutcome:
    """One entry's result, carrying its exception rather than raising it."""

    label: str
    elapsed_s: float
    error: BaseException | None
    meta: Any


def run_bake_entries(
    entries: Sequence[tuple[str, Callable[[], Any], Any]],
    *,
    label: str = "bake",
) -> list[BakeOutcome]:
    "Run labelled compile entries and return ordered outcomes with any exceptions."

    def _timed(fn: Callable[[], Any], entry_label: str, meta: Any) -> BakeOutcome:
        t0 = time.monotonic()
        try:
            fn()
        except Exception as e:  # noqa: BLE001 — policy belongs to the caller
            return BakeOutcome(entry_label, time.monotonic() - t0, e, meta)
        return BakeOutcome(entry_label, time.monotonic() - t0, None, meta)

    from functools import partial

    return run_bake_tasks(
        [partial(_timed, fn, lbl, meta) for lbl, fn, meta in entries], label=label
    )
