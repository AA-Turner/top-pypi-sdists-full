"""Sample active image work and download throughput with bounded reads."""

import json
import logging
import os
import re
import sqlite3
import stat
import time
from collections import deque
from contextlib import closing, suppress
from pathlib import Path

from cosmosforge.core.images.remote.telemetry import process_start

from .capacity import annotate, capacity_sample
from .progress import package_peak, parse

_LIMIT = 512
_MARKER = re.compile(r"[0-9]+-[0-9a-f]{32}\.json")
_WINDOW = 3600
_MAX_AGE = 45
_PHASES = {"Waiting for build slot", "Checking cache", "Preparing image", "Building image", "Pulling image",
           "Publishing to registry", "Loading image", "Exporting image"}
_ROUTES = {
    "build-upstream-acr.log": "ACR base cache", "build-mirrors.log": "Domestic mirrors",
    "build-mirrors-pypi-fallback.log": "Fallback PyPI mirror", "build-overseas.log": "Overseas builder",
    "build-remote.log": "Remote Docker", "pull-remote.log": "Remote Docker",
    "pull-mirrors.log": "Registry mirror", "pull-overseas.log": "Overseas relay",
    "pull-upstream.log": "Upstream registry", "upstream-acr.log": "ACR base cache",
    "overlay.log": "Runtime overlay", "compose.log": "Harbor Compose",
}
_FIELDS = ("owner", "run", "task", "job", "workload", "role", "image")


def open_regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError("Not a regular file")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def log_tail(stream, offset, end):
    start = max(offset, end - 131072)
    stream.seek(start)
    if start > offset:
        stream.readline(131072)
    start = stream.tell()
    return start, stream.read(max(0, end - start))


def ingress_counter(netdev="/proc/net/dev", routes="/proc/net/route"):
    """Read only default-route interfaces to avoid counting bridge traffic twice."""
    with open(routes) as stream:
        names = {row[0] for line in stream if len(row := line.split()) >= 4
                 and row[1] == "00000000" and int(row[3], 16) & 1}
    with open(netdev) as stream:
        counters = {name.strip(): int(values.split()[0]) for line in stream if ":" in line
                    for name, values in [line.split(":", 1)] if name.strip() in names}
    return counters


def _difference(current, previous, seconds):
    if not current or current.keys() != previous.keys() or not 0 < seconds <= _MAX_AGE:
        return None
    if any(current[key] < previous[key] for key in current):
        return None
    return round(sum(current[key] - previous[key] for key in current) / seconds)


class BuildMonitor:
    def __init__(self, runs, database=None):
        self.runs = runs.resolve()
        self.directory = self.runs.parent / "image-cache" / "activity"
        self.database = database
        self.previous = {}
        self.network = None
        self.history = deque(maxlen=250)

    def _log_progress(self, marker, data, now, seen):
        path = data.get("log")
        if not isinstance(path, str) or marker["phase"] not in {"Pulling image", "Building image"}:
            return
        # Markers come from workers, but logs can sit next to uploaded data.
        path = Path(path)
        marker["route"] = _ROUTES.get(path.name)
        if not path.is_absolute() or not path.parent.resolve().is_relative_to(self.runs):
            return
        try:
            with open_regular(path) as stream:
                info = os.fstat(stream.fileno())
                offset = int(data["offset"])
                key = (marker["id"], str(path), info.st_ino, data["phase_at"], offset)
                previous = self.previous.get(key)
                if previous:
                    stamp, old_size, old_time, old, details = previous
                    if old_size == info.st_size and old_time == info.st_mtime_ns:
                        marker.update(details)
                        seen[key] = (now, old_size, old_time, old, details)
                        return
                    if info.st_size <= old_size:
                        previous = None
                start, raw = log_tail(stream, offset, info.st_size)
        except (OSError, ValueError, TypeError):
            return
        lines = raw.decode(errors="replace").splitlines()
        details, counters, totals = parse(lines, marker["phase"])
        details["log_updated_at"] = info.st_mtime if lines else None
        if totals:
            details.update(downloaded_bytes=sum(counters.values()), total_bytes=sum(totals.values()))
        marker.update(details)
        seen[key] = (now, info.st_size, info.st_mtime_ns, counters, details)
        if now - info.st_mtime > _MAX_AGE:
            return
        if marker["phase"] == "Building image":
            # Establish a baseline on restart instead of replaying old downloads.
            if previous or now - data["phase_at"] <= _MAX_AGE:
                fresh = raw[max(0, old_size - start):] if previous else raw
                peak = package_peak(fresh.decode(errors="replace").splitlines())
                if peak is not None:
                    marker["package_peak_bps"] = peak
        if previous and counters:
            shared = {layer: count for layer, count in old.items() if layer in counters}
            matched = {layer: counters[layer] for layer in shared}
            if delta := _difference(matched, shared, now - stamp):
                marker.update(download_bps=delta, rate_source="Layer delta")
            elif info.st_size != old_size and delta == 0 and marker["action"] in {"Downloading", "Downloading layers"}:
                marker.update(download_bps=0, rate_source="Layer delta")

    def _marker(self, path):
        try:
            with open_regular(path) as stream:
                data = json.loads(stream.read(16384))
            pid = int(path.name.split("-", 1)[0])
            if data["pid"] != pid or not data["process_start"]:
                return None
            try:
                same_process = process_start(pid) == data["process_start"]
            except FileNotFoundError:
                same_process = False
            if same_process:
                return data
            # The name is unique to that activity. No live writer can reuse it.
            with suppress(OSError):
                path.unlink(missing_ok=True)
            return None
        except (OSError, ValueError, IndexError, KeyError, TypeError):
            return None

    def _rows(self, now):
        seen, rows = {}, []
        paths = []
        try:
            with os.scandir(self.directory) as entries:
                for entry in entries:
                    if _MARKER.fullmatch(entry.name):
                        paths.append(self.directory / entry.name)
                        if len(paths) > _LIMIT:
                            break
        except FileNotFoundError:
            pass
        for path in paths[:_LIMIT]:
            if (data := self._marker(path)) is None:
                continue
            phase = data.get("phase")
            if phase not in _PHASES:
                continue
            marker = {key: str(data[key])[:512] for key in _FIELDS if isinstance(data.get(key), str)}
            marker.update(id=path.stem, phase=phase, started_at=data["started_at"],
                          phase_at=data["phase_at"], slot=data.get("slot"))
            annotate(marker, data["pid"], self.directory.parent)
            self._log_progress(marker, data, now, seen)
            rows.append(marker)
        self.previous = seen
        return sorted(rows, key=lambda row: row["started_at"]), len(paths) > _LIMIT

    def _series(self, sample):
        if self.database is not None:
            try:
                with closing(sqlite3.connect(self.database, timeout=2)) as db, db:
                    db.execute("""CREATE TABLE IF NOT EXISTS build_download_samples (
                        stamp REAL PRIMARY KEY, download_bps INTEGER, ingress_bps INTEGER)""")
                    columns = {row[1] for row in db.execute("PRAGMA table_info(build_download_samples)")}
                    for column in sample.keys() - columns:
                        db.execute(f"ALTER TABLE build_download_samples ADD COLUMN {column} INTEGER")
                    names = ", ".join(sample)
                    db.execute("DELETE FROM build_download_samples WHERE stamp < ?", (sample["stamp"] - _WINDOW,))
                    placeholders = ", ".join("?" for _ in sample)
                    db.execute(f"INSERT INTO build_download_samples ({names}) VALUES ({placeholders})",
                               tuple(sample.values()))
                    return [dict(zip(sample, row)) for row in db.execute(
                        f"SELECT {names} FROM build_download_samples ORDER BY stamp")]
            except sqlite3.Error:
                logging.getLogger(__name__).warning("Could not store build download samples")
        self.history.append(sample)
        return [row for row in self.history if row["stamp"] >= sample["stamp"] - _WINDOW]

    def sample(self):
        now = time.time()
        rows, truncated = self._rows(now)
        downloading = [row for row in rows if row["phase"] in {"Pulling image", "Building image"}]
        rates = [row["download_bps"] for row in downloading if "download_bps" in row]
        packages = [row["package_peak_bps"] for row in downloading if "package_peak_bps" in row]
        total = sum(rates) if rates else (None if downloading or truncated else 0)
        rx = None
        try:
            counters = ingress_counter()
            if self.network:
                stamp, previous = self.network
                rx = _difference(counters, previous, now - stamp)
            self.network = (now, counters)
        except (OSError, ValueError):
            self.network = None
        point = {
            "stamp": now, "download_bps": total, "ingress_bps": rx,
            "package_peak_bps": max(packages, default=None), "package_builds": len(packages),
            "measured": len(rates), "eligible": len(downloading), "truncated": truncated,
            **capacity_sample(rows, now, truncated),
            "active": len(rows), "waiting": sum(r["phase"] == "Waiting for build slot" for r in rows),
            "pulling": sum(r["phase"] == "Pulling image" for r in rows),
            "publishing": sum(r["phase"] == "Publishing to registry" for r in rows),
            "building": sum(r["phase"] == "Building image" for r in rows),
        }
        return {**point, "rows": rows, "interfaces": sorted(self.network[1]) if self.network else [],
                "series": self._series(point)}
