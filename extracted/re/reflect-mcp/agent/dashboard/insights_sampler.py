"""Background /proc sampler for the dashboard insights page.

Runs every 10 seconds inside the dashboard process (off the request path).
Reads Linux /proc files, writes readings into agent/runtime/state.db, and
prunes old detail rows into minute/hour averages.

One sampler writes to a state.db at a time: it holds an flock on
proc-sampler.lock beside the database. A sampler in another process on the
same database waits, tries again every minute, and takes over when the
holder's process ends.

Schema (created lazily in state.db):

  proc_samples          10-second raw readings; kept for 24 h
  proc_samples_minute   1-minute averages;      kept for 30 d
  proc_samples_hour     1-hour averages;         kept indefinitely

Health score formula (documented here and shown on the Health tab):

  base = 100
  deductions:
    cpu_pct  > 90% → −30     cpu_pct  > 70% → −15     cpu_pct > 50% → −5
    mem_pct  > 90% → −20     mem_pct  > 80% → −10     mem_pct > 70% → −5
    load1    > 2×ncpu → −20  load1    > ncpu  → −10
    swap_pct > 50% → −10     swap_pct > 20%  → −5
    fullest filesystem > 95% used → −40     > 85% used → −20
  score = max(0, min(100, base + deductions))

The fullest filesystem is the highest percent used among the rows of
disk_space_samples (agent/dashboard/insights_disk.py) at the sample's
time. A sample from before that table existed has none, and the higher
of its disk_root_pct and disk_mnt_pct is used.
"""
from __future__ import annotations

import fcntl
import logging
import os
import sqlite3
import threading
import time
from pathlib import Path

from agent.dashboard import insights_disk

_log = logging.getLogger(__name__)

# Retention: 24 h of 10-second rows = 8640 rows
_DETAIL_WINDOW_S = 86400          # 24 h
# Prune interval: run pruning every 60 seconds
_PRUNE_INTERVAL_S = 60
# Sample interval
_SAMPLE_INTERVAL_S = 10
# The file beside state.db that the one writing sampler holds an flock on,
# and how often a sampler without it tries again.
LOCK_NAME = "proc-sampler.lock"
_LOCK_RETRY_S = 60

_DDL = """
CREATE TABLE IF NOT EXISTS proc_samples (
    ts            INTEGER PRIMARY KEY,
    cpu_pct       REAL,
    load1         REAL,
    load5         REAL,
    load15        REAL,
    mem_used_pct  REAL,
    mem_cache_pct REAL,
    swap_used_pct REAL,
    disk_root_pct REAL,
    disk_mnt_pct  REAL,
    disk_reads_kb REAL,
    disk_writes_kb REAL,
    net_rx_kb     REAL,
    net_tx_kb     REAL
);
CREATE TABLE IF NOT EXISTS proc_samples_minute (
    ts            INTEGER PRIMARY KEY,
    cpu_pct       REAL,
    load1         REAL,
    load5         REAL,
    load15        REAL,
    mem_used_pct  REAL,
    mem_cache_pct REAL,
    swap_used_pct REAL,
    disk_root_pct REAL,
    disk_mnt_pct  REAL,
    disk_reads_kb REAL,
    disk_writes_kb REAL,
    net_rx_kb     REAL,
    net_tx_kb     REAL
);
CREATE TABLE IF NOT EXISTS proc_samples_hour (
    ts            INTEGER PRIMARY KEY,
    cpu_pct       REAL,
    load1         REAL,
    load5         REAL,
    load15        REAL,
    mem_used_pct  REAL,
    mem_cache_pct REAL,
    swap_used_pct REAL,
    disk_root_pct REAL,
    disk_mnt_pct  REAL,
    disk_reads_kb REAL,
    disk_writes_kb REAL,
    net_rx_kb     REAL,
    net_tx_kb     REAL
);
"""

_COLS = [
    "cpu_pct", "load1", "load5", "load15",
    "mem_used_pct", "mem_cache_pct", "swap_used_pct",
    "disk_root_pct", "disk_mnt_pct",
    "disk_reads_kb", "disk_writes_kb",
    "net_rx_kb", "net_tx_kb",
]


# ── /proc readers ─────────────────────────────────────────────────────────────

def _read_cpu_stat() -> dict[str, int]:
    """Return /proc/stat aggregate cpu line as a dict of field sums."""
    try:
        with open("/proc/stat") as f:
            line = f.readline()
        parts = line.split()
        # fields: user nice system idle iowait irq softirq steal guest guest_nice
        keys = ["user", "nice", "system", "idle", "iowait",
                "irq", "softirq", "steal", "guest", "guest_nice"]
        return {k: int(v) for k, v in zip(keys, parts[1:])}
    except OSError:
        return {}


def _cpu_pct(prev: dict[str, int], cur: dict[str, int]) -> float | None:
    """Compute CPU % from two consecutive /proc/stat readings."""
    if not prev or not cur:
        return None
    total_prev = sum(prev.values())
    total_cur = sum(cur.values())
    idle_prev = prev.get("idle", 0) + prev.get("iowait", 0)
    idle_cur = cur.get("idle", 0) + cur.get("iowait", 0)
    total_diff = total_cur - total_prev
    idle_diff = idle_cur - idle_prev
    if total_diff <= 0:
        return 0.0
    return round((1.0 - idle_diff / total_diff) * 100.0, 1)


def _read_loadavg() -> tuple[float, float, float]:
    """Return (load1, load5, load15) from /proc/loadavg."""
    try:
        with open("/proc/loadavg") as f:
            parts = f.read().split()
        return float(parts[0]), float(parts[1]), float(parts[2])
    except (OSError, IndexError, ValueError):
        return 0.0, 0.0, 0.0


def _read_meminfo() -> dict[str, int]:
    """Return key memory fields in kB from /proc/meminfo."""
    fields = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if ":" not in line:
                    continue
                key, _, val_unit = line.partition(":")
                val_part = val_unit.strip().split()
                fields[key.strip()] = int(val_part[0]) if val_part else 0
    except OSError:
        pass
    return fields


def _mem_pcts(fields: dict[str, int]) -> tuple[float, float, float]:
    """Return (used_pct, cache_pct, swap_used_pct)."""
    total = fields.get("MemTotal", 0)
    avail = fields.get("MemAvailable", fields.get("MemFree", 0))
    cached = fields.get("Cached", 0) + fields.get("Buffers", 0)
    swap_total = fields.get("SwapTotal", 0)
    swap_free = fields.get("SwapFree", 0)

    if total <= 0:
        return 0.0, 0.0, 0.0
    used_pct = round((total - avail) / total * 100, 1)
    cache_pct = round(cached / total * 100, 1)
    swap_used_pct = round((swap_total - swap_free) / swap_total * 100, 1) if swap_total > 0 else 0.0
    return used_pct, cache_pct, swap_used_pct


def _read_diskstats() -> dict[str, dict[str, int]]:
    """Return per-device sector read/write counts from /proc/diskstats."""
    devs: dict[str, dict[str, int]] = {}
    try:
        with open("/proc/diskstats") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 14:
                    continue
                dev = parts[2]
                # Only whole disks (sda, vda, nvme0n1, etc.), not partitions
                if any(c.isdigit() for c in dev) and not dev.startswith("nvme"):
                    continue
                devs[dev] = {
                    "reads_sectors": int(parts[5]),
                    "writes_sectors": int(parts[9]),
                }
    except OSError:
        pass
    return devs


def _disk_io_kb(prev: dict, cur: dict, elapsed: float) -> tuple[float, float]:
    """Compute KB/s read/write across all disks from two readings."""
    if not prev or not cur or elapsed <= 0:
        return 0.0, 0.0
    rd = wr = 0
    for dev in cur:
        if dev in prev:
            rd += cur[dev]["reads_sectors"] - prev[dev]["reads_sectors"]
            wr += cur[dev]["writes_sectors"] - prev[dev]["writes_sectors"]
    # Sector = 512 bytes = 0.5 KB
    return round(max(0, rd * 0.5 / elapsed), 2), round(max(0, wr * 0.5 / elapsed), 2)


def _read_net_dev() -> dict[str, dict[str, int]]:
    """Return per-interface byte counts from /proc/net/dev."""
    ifaces: dict[str, dict[str, int]] = {}
    try:
        with open("/proc/net/dev") as f:
            for line in f:
                if ":" not in line:
                    continue
                iface, _, stats = line.partition(":")
                parts = stats.split()
                if len(parts) < 9:
                    continue
                ifaces[iface.strip()] = {
                    "rx_bytes": int(parts[0]),
                    "tx_bytes": int(parts[8]),
                }
    except OSError:
        pass
    return ifaces


def _net_kb(prev: dict, cur: dict, elapsed: float) -> tuple[float, float]:
    """Compute KB/s rx/tx across all non-lo interfaces."""
    if not prev or not cur or elapsed <= 0:
        return 0.0, 0.0
    rx = tx = 0
    for iface in cur:
        if iface == "lo":
            continue
        if iface in prev:
            rx += cur[iface]["rx_bytes"] - prev[iface]["rx_bytes"]
            tx += cur[iface]["tx_bytes"] - prev[iface]["tx_bytes"]
    return round(max(0, rx / 1024 / elapsed), 2), round(max(0, tx / 1024 / elapsed), 2)


def _disk_use_pct(mountpoint: str) -> float:
    """Return disk use % for a mount point (0.0 if unavailable)."""
    try:
        st = os.statvfs(mountpoint)
        total = st.f_blocks * st.f_frsize
        free = st.f_bfree * st.f_frsize
        if total <= 0:
            return 0.0
        return round((total - free) / total * 100, 1)
    except OSError:
        return 0.0


# ── Health score formula ──────────────────────────────────────────────────────

HEALTH_FORMULA = (
    "base=100; deduct by: "
    "cpu>90→-30, cpu>70→-15, cpu>50→-5; "
    "mem>90→-20, mem>80→-10, mem>70→-5; "
    "load1>2×ncpu→-20, load1>ncpu→-10; "
    "swap>50→-10, swap>20→-5; "
    "fullest disk>95→-40, fullest disk>85→-20"
)


def compute_health(row: dict) -> int:
    """Compute 0-100 health score from a sample row dict."""
    ncpu = os.cpu_count() or 1
    score = 100
    cpu = row.get("cpu_pct") or 0
    mem = row.get("mem_used_pct") or 0
    load1 = row.get("load1") or 0
    swap = row.get("swap_used_pct") or 0
    # The fullest filesystem; a row from before disk_space_samples has
    # only the two older columns.
    disk_max = row.get("disk_max_pct")
    if disk_max is None:
        disk_max = max(row.get("disk_root_pct") or 0, row.get("disk_mnt_pct") or 0)

    if cpu > 90:
        score -= 30
    elif cpu > 70:
        score -= 15
    elif cpu > 50:
        score -= 5

    if mem > 90:
        score -= 20
    elif mem > 80:
        score -= 10
    elif mem > 70:
        score -= 5

    if load1 > 2 * ncpu:
        score -= 20
    elif load1 > ncpu:
        score -= 10

    if swap > 50:
        score -= 10
    elif swap > 20:
        score -= 5

    score -= insights_disk.score_deduction(disk_max)

    return max(0, min(100, score))


# ── Sampler thread ────────────────────────────────────────────────────────────

class ProcSampler(threading.Thread):
    """Background thread that samples /proc every 10 seconds."""

    def __init__(self, db_path: Path):
        super().__init__(daemon=True, name="proc-sampler")
        self.db_path = db_path
        # Not named _stop: threading.Thread has a method of that name, and
        # an Event in its place makes join() and is_alive() raise once the
        # thread has ended.
        self._stop_event = threading.Event()
        self._lock_fd: int | None = None
        # Rows this sampler has written; 0 while another one holds the lock.
        self.samples_written = 0

    def stop(self):
        self._stop_event.set()

    @property
    def holds_lock(self) -> bool:
        return self._lock_fd is not None

    def run(self):
        try:
            # One sampler writes to a state.db at a time. Every dashboard
            # process on a project starts one (the live dashboard, and each
            # preview a track runs on the same project), and two of them
            # double the rows. A sampler that does not get the lock tries
            # again every minute, so it takes over when the holder ends.
            while not self._take_lock():
                if self._stop_event.wait(_LOCK_RETRY_S):
                    return
            self._run()
        except Exception:
            _log.exception("proc-sampler crashed")
        finally:
            self._release_lock()

    def _take_lock(self) -> bool:
        """Take the lock file beside the database, without waiting.

        The lock is an flock, so it ends when this process ends, however
        it ends. A process started before this lock existed does not take
        it and goes on sampling until it is restarted.
        """
        path = self.db_path.parent / LOCK_NAME
        try:
            fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        except OSError:
            return False
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self._lock_fd = fd
        return True

    def _release_lock(self) -> None:
        fd, self._lock_fd = self._lock_fd, None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        for stmt in _DDL.strip().split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(stmt)
        conn.commit()
        return conn

    def _run(self):
        conn = self._get_conn()
        prev_cpu = _read_cpu_stat()
        prev_disk = _read_diskstats()
        prev_net = _read_net_dev()
        prev_ts = time.time()
        last_prune = prev_ts
        disk_space = insights_disk.DiskSpaceRecorder()

        while not self._stop_event.wait(_SAMPLE_INTERVAL_S):
            t0 = time.monotonic()
            try:
                now = time.time()
                elapsed = now - prev_ts

                cur_cpu = _read_cpu_stat()
                cpu = _cpu_pct(prev_cpu, cur_cpu)
                prev_cpu = cur_cpu

                load1, load5, load15 = _read_loadavg()
                mem_fields = _read_meminfo()
                mem_used, mem_cache, swap_used = _mem_pcts(mem_fields)

                cur_disk = _read_diskstats()
                disk_reads_kb, disk_writes_kb = _disk_io_kb(prev_disk, cur_disk, elapsed)
                prev_disk = cur_disk

                cur_net = _read_net_dev()
                net_rx_kb, net_tx_kb = _net_kb(prev_net, cur_net, elapsed)
                prev_net = cur_net

                disk_root_pct = _disk_use_pct("/")
                disk_mnt_pct = _disk_use_pct("/mnt/ext")

                ts_int = int(now)
                conn.execute(
                    "INSERT OR REPLACE INTO proc_samples "
                    "(ts, cpu_pct, load1, load5, load15, mem_used_pct, mem_cache_pct, "
                    " swap_used_pct, disk_root_pct, disk_mnt_pct, "
                    " disk_reads_kb, disk_writes_kb, net_rx_kb, net_tx_kb) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (ts_int, cpu, load1, load5, load15, mem_used, mem_cache,
                     swap_used, disk_root_pct, disk_mnt_pct,
                     disk_reads_kb, disk_writes_kb, net_rx_kb, net_tx_kb),
                )
                conn.commit()
                self.samples_written += 1
                prev_ts = now

                # Disk space per filesystem, once per 5 minutes.
                disk_space.tick(conn, now)

                # Pruning pass (every minute)
                if now - last_prune >= _PRUNE_INTERVAL_S:
                    self._prune(conn, now)
                    last_prune = now

                cost_ms = (time.monotonic() - t0) * 1000
                if cost_ms > 50:
                    _log.warning("proc-sampler slow: %.1f ms", cost_ms)
            except Exception:
                _log.exception("proc-sampler sample error")

    def _prune(self, conn: sqlite3.Connection, now: float) -> None:
        """Roll up old detail rows and prune to retention windows."""
        try:
            cutoff_detail = int(now) - _DETAIL_WINDOW_S  # 24 h ago
            cutoff_minute = int(now) - 86400 * 30         # 30 d ago

            # Roll up detail rows older than 24h into proc_samples_minute
            # Group by minute bucket (floor to 60s)
            conn.execute(f"""
                INSERT OR IGNORE INTO proc_samples_minute
                (ts, {",".join(_COLS)})
                SELECT
                    (ts / 60) * 60,
                    {",".join(f"AVG({c})" for c in _COLS)}
                FROM proc_samples
                WHERE ts < ?
                GROUP BY ts / 60
            """, (cutoff_detail,))

            # Delete old detail rows
            conn.execute("DELETE FROM proc_samples WHERE ts < ?", (cutoff_detail,))

            # Roll up minute rows older than 30d into proc_samples_hour
            cutoff_minute_to_hour = int(now) - 86400 * 30
            conn.execute(f"""
                INSERT OR IGNORE INTO proc_samples_hour
                (ts, {",".join(_COLS)})
                SELECT
                    (ts / 3600) * 3600,
                    {",".join(f"AVG({c})" for c in _COLS)}
                FROM proc_samples_minute
                WHERE ts < ?
                GROUP BY ts / 3600
            """, (cutoff_minute_to_hour,))

            # Delete old minute rows
            conn.execute("DELETE FROM proc_samples_minute WHERE ts < ?", (cutoff_minute,))

            conn.commit()
        except Exception:
            _log.exception("proc-sampler prune error")


# ── Wake process mapping ──────────────────────────────────────────────────────

def _proc_children(pid: int) -> list[int]:
    """Return list of child PIDs for a given PID (from /proc/<n>/status)."""
    children = []
    try:
        proc_dir = Path("/proc")
        for entry in proc_dir.iterdir():
            if not entry.name.isdigit():
                continue
            try:
                status = (entry / "status").read_text()
                ppid = None
                this_pid = None
                for line in status.splitlines():
                    if line.startswith("PPid:"):
                        ppid = int(line.split()[1])
                    elif line.startswith("Pid:"):
                        this_pid = int(line.split()[1])
                if ppid == pid and this_pid:
                    children.append(this_pid)
            except (OSError, ValueError):
                pass
    except OSError:
        pass
    return children


def _proc_tree_pids(root_pid: int, depth: int = 4) -> list[int]:
    """Return all PIDs in the process tree rooted at root_pid (BFS)."""
    if depth <= 0:
        return []
    pids = [root_pid]
    queue = [root_pid]
    seen = {root_pid}
    while queue and depth > 0:
        depth -= 1
        next_queue = []
        for p in queue:
            for child in _proc_children(p):
                if child not in seen:
                    seen.add(child)
                    pids.append(child)
                    next_queue.append(child)
        queue = next_queue
    return pids


def _pid_cpu_seconds(pid: int) -> float:
    """Return CPU seconds used by a PID (from /proc/<pid>/stat)."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text().split()
        # Fields 13 (utime) and 14 (stime) are in clock ticks
        clk_tck = os.sysconf("SC_CLK_TCK") or 100
        utime = int(stat[13])
        stime = int(stat[14])
        return (utime + stime) / clk_tck
    except (OSError, IndexError, ValueError):
        return 0.0


def wake_process_map(tracks_root: Path) -> dict[str, dict]:
    """Map currently-running wakes to their CPU/memory stats.

    Returns dict: track_name → {pid, cpu_seconds, mem_rss_kb}
    Processes not belonging to any wake are keyed as "system".

    Reads wake.lock files (which contain only the supervisor PID) and
    walks the process tree from that PID.
    """
    result: dict[str, dict] = {}
    for lock_file in tracks_root.glob("*/wake.lock"):
        if lock_file.parent.is_symlink():  # an old name of a track
            continue
        track = lock_file.parent.name
        try:
            pid = int(lock_file.read_text().strip())
        except (OSError, ValueError):
            continue
        pids = _proc_tree_pids(pid)
        cpu_s = sum(_pid_cpu_seconds(p) for p in pids)
        mem_kb = 0.0
        for p in pids:
            try:
                stat_m = Path(f"/proc/{p}/status").read_text()
                for line in stat_m.splitlines():
                    if line.startswith("VmRSS:"):
                        mem_kb += int(line.split()[1])
                        break
            except (OSError, ValueError):
                pass
        result[track] = {"pid": pid, "pids": pids, "cpu_seconds": round(cpu_s, 2),
                         "mem_rss_kb": round(mem_kb, 0)}
    return result
