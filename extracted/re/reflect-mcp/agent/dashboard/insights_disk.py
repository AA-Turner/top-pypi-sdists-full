# @scry.entry
# id: code.dashboard-insights-disk-space~ced1ee93
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:insights", "insights",
#        "topic:disk-space", "disk-space", "disk-utilization",
#        "health-score", "swimlane", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Disk space for the Insights page (originator request f35e3c59,
#   2026-12-17, after /mnt/ext filled up at 21:11Z). Every 5 minutes the
#   /proc sampler records, for each real mounted filesystem, its mount
#   point, size, used and available bytes in the table
#   disk_space_samples of agent/runtime/state.db (rows are kept, not
#   pruned). read_filesystems reads /proc/mounts and leaves out tmpfs,
#   devtmpfs, squashfs, overlay, pseudo filesystems (a device name with
#   no slash) and /boot. Percent used is df's: used / (used + available).
#   Thresholds: amber above 85%, red above 95%. The health score takes
#   20 points when the fullest filesystem is above 85% and 40 above 95%.
#   range_data gives, for a range, each filesystem's newest figures, its
#   fill rate in bytes a day (first to last sample of the range), the
#   days until full at that rate, and its percent used at each sample
#   time of the page. Also: disk space sampler, disk_space_samples,
#   filesystem usage, volume full, fill rate, days until full, df,
#   statvfs, mount filter, disk threshold 85 95, No space left on device.
# rationale: >
#   Nothing on the dashboard showed free space when /mnt/ext filled up
#   and wakes failed. One module holds the sampling, the thresholds, the
#   score rule and the fill rate, so the page, the API and the sampler
#   agree.
# applies: >
#   changing which filesystems Insights shows, changing the disk space
#   thresholds or the score deduction, changing the fill rate, debugging
#   a missing filesystem on the Insights Health view
# seeded_questions:
#   - "Where does the Insights page get disk space from?"
#   - "Which filesystems does the disk space sampler skip?"
#   - "How is the disk fill rate computed?"
#   - "How does disk space count in the health score?"
#   - "disk_space_samples table state.db"
# @scry.entry.end
"""Disk space per filesystem for the Insights page."""
from __future__ import annotations

import os
import sqlite3

# One sample of every filesystem each 5 minutes.
SAMPLE_INTERVAL_S = 300
# Percent used above which a filesystem is amber, and red.
WARN_PCT = 85.0
BAD_PCT = 95.0
# Points the health score loses for the fullest filesystem.
SCORE_WARN = 20
SCORE_BAD = 40
# A sample stands for the times after it for at most this long.
HOLD_S = 3 * SAMPLE_INTERVAL_S
# The shortest span of samples a fill rate is computed from.
MIN_RATE_SPAN_S = 2 * SAMPLE_INTERVAL_S

_SKIP_FSTYPES = frozenset({"tmpfs", "devtmpfs", "squashfs", "overlay"})

_DDL = """
CREATE TABLE IF NOT EXISTS disk_space_samples (
    ts          INTEGER NOT NULL,
    mount       TEXT    NOT NULL,
    size_bytes  INTEGER NOT NULL,
    used_bytes  INTEGER NOT NULL,
    avail_bytes INTEGER NOT NULL,
    PRIMARY KEY (ts, mount)
)
"""


def _unescape(field: str) -> str:
    """/proc/mounts writes a space as \\040, a tab as \\011 and so on."""
    out, i = [], 0
    while i < len(field):
        if field[i] == "\\" and field[i + 1:i + 4].isdigit():
            out.append(chr(int(field[i + 1:i + 4], 8)))
            i += 4
        else:
            out.append(field[i])
            i += 1
    return "".join(out)


def _is_boot(mount: str) -> bool:
    return mount == "/boot" or mount.startswith("/boot/")


def read_filesystems(mounts_path: str = "/proc/mounts", statvfs=os.statvfs) -> list[dict]:
    """The real mounted filesystems, by mount point.

    Left out: tmpfs, devtmpfs, squashfs and overlay; a pseudo filesystem
    (its device name has no slash: proc, sysfs, cgroup2); /boot and what
    is mounted under it; a filesystem of size 0. A device mounted at
    several points is listed once, at its shortest mount point.
    """
    try:
        with open(mounts_path) as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    by_device: dict[str, str] = {}
    for line in lines:
        parts = line.split()
        if len(parts) < 3:
            continue
        device, mount, fstype = _unescape(parts[0]), _unescape(parts[1]), parts[2]
        if fstype in _SKIP_FSTYPES or "/" not in device or _is_boot(mount):
            continue
        seen = by_device.get(device)
        if seen is None or len(mount) < len(seen):
            by_device[device] = mount
    out = []
    for mount in sorted(by_device.values()):
        try:
            st = statvfs(mount)
        except OSError:
            continue
        size = st.f_blocks * st.f_frsize
        if size <= 0:
            continue
        out.append({
            "mount": mount,
            "size": size,
            "used": (st.f_blocks - st.f_bfree) * st.f_frsize,
            "avail": st.f_bavail * st.f_frsize,
        })
    return out


def used_pct(used: int, avail: int) -> float:
    """Percent used as df prints it: used / (used + available)."""
    total = used + avail
    return round(used / total * 100, 2) if total > 0 else 0.0


def level(pct: float) -> str:
    """ok, warn (above 85%) or bad (above 95%)."""
    return "bad" if pct > BAD_PCT else "warn" if pct > WARN_PCT else "ok"


def score_deduction(pct: float) -> int:
    """Points the health score loses for the fullest filesystem."""
    return SCORE_BAD if pct > BAD_PCT else SCORE_WARN if pct > WARN_PCT else 0


class DiskSpaceRecorder:
    """Writes one sample of every filesystem per 5-minute bucket.

    The /proc sampler calls tick() on each of its passes. When more than
    one sampler runs, the one that reaches a bucket first writes it and
    the others find the rows there.
    """

    def __init__(self, read=None):
        # None: read_filesystems, looked up at each sample.
        self._read = read
        self._bucket: int | None = None

    def tick(self, conn: sqlite3.Connection, now: float) -> bool:
        """True when this call wrote the bucket's rows."""
        bucket = int(now) // SAMPLE_INTERVAL_S * SAMPLE_INTERVAL_S
        if bucket == self._bucket:
            return False
        conn.execute(_DDL)
        self._bucket = bucket
        if conn.execute("SELECT 1 FROM disk_space_samples WHERE ts >= ? LIMIT 1", (bucket,)).fetchone():
            return False
        rows = [(int(now), fs["mount"], fs["size"], fs["used"], fs["avail"]) for fs in (self._read or read_filesystems)()]
        if not rows:
            return False
        conn.executemany(
            "INSERT OR IGNORE INTO disk_space_samples (ts, mount, size_bytes, used_bytes, avail_bytes) "
            "VALUES (?,?,?,?,?)", rows)
        conn.commit()
        return True


# A point is (ts, size, used, avail).
Point = tuple[int, int, int, int]


def points_in_range(conn: sqlite3.Connection, where: str, params: list) -> dict[str, list[Point]]:
    """Each filesystem's samples in the range, oldest first. {} with no table."""
    if not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='disk_space_samples'").fetchone():
        return {}
    out: dict[str, list[Point]] = {}
    for r in conn.execute(
            f"SELECT ts, mount, size_bytes, used_bytes, avail_bytes FROM disk_space_samples "
            f"WHERE {where} ORDER BY ts", params):
        out.setdefault(r[1], []).append((r[0], r[2], r[3], r[4]))
    return out


def fill_rate(points: list[Point]) -> float | None:
    """Bytes a day from the first to the last sample; None when they span too little."""
    if len(points) < 2:
        return None
    span = points[-1][0] - points[0][0]
    if span < MIN_RATE_SPAN_S:
        return None
    return (points[-1][2] - points[0][2]) / span * 86400


def days_until_full(avail: int, rate: float | None) -> float | None:
    """Days until no space is available at `rate`; None when it is not filling."""
    if rate is None or rate <= 0:
        return None
    return avail / rate


def aligned_pct(points: list[Point], times: list[int], resolution_s: int) -> list[float | None]:
    """Percent used at each of `times` (ascending): the newest sample at or
    before the time and at most HOLD_S old. A row of minute or hour
    averages covers the time from its ts on, so a sample inside that
    time counts for it.
    """
    ahead = resolution_s - 1 if resolution_s > 10 else 0
    out: list[float | None] = []
    j = -1
    for t in times:
        while j + 1 < len(points) and points[j + 1][0] <= t + ahead:
            j += 1
        if j >= 0 and points[j][0] >= t - HOLD_S:
            out.append(used_pct(points[j][2], points[j][3]))
        else:
            out.append(None)
    return out


def range_data(conn: sqlite3.Connection, where: str, params: list,
               times: list[int], resolution_s: int) -> dict:
    """What the page shows of disk space for a range.

      {
        "filesystems": [{
          "mount": str, "size_bytes": int, "used_bytes": int,
          "avail_bytes": int,           # of the newest sample in the range
          "used_pct": float, "level": "ok" | "warn" | "bad",
          "sampled_ts": int, "sample_count": int,
          "fill_bytes_per_day": float | None,
          "days_until_full": float | None,
          "used_pct_series": [float | None, ...],   # one per `times`
        }, ...],                        # by mount point
        "max_pct_series": [float | None, ...],      # the fullest, per time
      }
    """
    by_mount = points_in_range(conn, where, params)
    filesystems = []
    max_series: list[float | None] = [None] * len(times)
    for mount in sorted(by_mount):
        pts = by_mount[mount]
        ts, size, used, avail = pts[-1]
        pct = used_pct(used, avail)
        rate = fill_rate(pts)
        series = aligned_pct(pts, times, resolution_s)
        for i, v in enumerate(series):
            if v is not None and (max_series[i] is None or v > max_series[i]):
                max_series[i] = v
        filesystems.append({
            "mount": mount, "size_bytes": size, "used_bytes": used, "avail_bytes": avail,
            "used_pct": pct, "level": level(pct),
            "sampled_ts": ts, "sample_count": len(pts),
            "fill_bytes_per_day": rate,
            "days_until_full": days_until_full(avail, rate),
            "used_pct_series": series,
        })
    return {"filesystems": filesystems, "max_pct_series": max_series}


# ── words, for the legacy page (the React page has its own, in
#    dashboard-ui/src/charts/diskspace.ts, with the same rules) ───────────

_UNITS = ["B", "KB", "MB", "GB", "TB", "PB"]


def _unit_of(n: float) -> int:
    u, v = 0, abs(n)
    while v >= 1024 and u < len(_UNITS) - 1:
        v /= 1024
        u += 1
    return u


def _in_unit(n: float, u: int) -> str:
    v = n / 1024 ** u
    return f"{v:.1f}" if abs(v) < 100 else f"{v:.0f}"


def format_bytes(n: float) -> str:
    """ "84.4 GB", "496 GB": steps of 1024, as df -h counts."""
    u = _unit_of(n)
    return f"{_in_unit(n, u)} {_UNITS[u]}"


def used_of_total(used: int, size: int) -> str:
    """ "78.6 of 496 GB used": both in the unit of the size."""
    u = _unit_of(size)
    return f"{_in_unit(used, u)} of {_in_unit(size, u)} {_UNITS[u]} used"


def fill_text(rate: float | None) -> str:
    """ "+2.1 GB/day", "-410 MB/day", "No change", or that it is not known yet."""
    if rate is None:
        return "Fill rate not known yet"
    if abs(rate) < 1024 ** 2:
        return "No change"
    return f"{'+' if rate > 0 else '-'}{format_bytes(abs(rate))}/day"


def full_text(days: float | None) -> str:
    """ "full in about 12 days"; empty when the filesystem is not filling."""
    if days is None:
        return ""
    if days < 1:
        h = max(1, int(days * 24 + 0.5))
        return f"full in about {h} hour{'' if h == 1 else 's'}"
    if days > 730:
        return "full in more than 2 years"
    d = int(days + 0.5)
    return f"full in about {d} day{'' if d == 1 else 's'}"
