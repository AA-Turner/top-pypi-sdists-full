# @scry.entry
# id: code.dashboard-folder-zip-jobs~9c436425
# kind: code
# status: active
# weight: 0.55
# tags: ["topic:dashboard", "dashboard", "topic:zip", "zip",
#        "topic:downloads", "downloads", "topic:jobs", "jobs"]
# summary: >
#   The job records of folder zips, one per folder, in
#   ~/.local/state/reflect/zips/<root hash>/ (outside the project): start a
#   build in its own process (systemd-run --user, so a dashboard restart
#   does not end it), read its state, cancel it, record that a window showed
#   the result, delete a kept zip, and expire zips 24 hours after they were
#   built. A build whose process is gone reads as failed. Also: folder zip
#   job, REFLECT_ZIP_DIR, retention, expiry sweep, seen marker.
# rationale: >
#   The dashboard and the build process share these files; one module owns
#   their layout.
# applies: >
#   changing how long a zip is kept, debugging a zip build that shows as
#   failed or never ends, finding where zips are stored
# seeded_questions:
#   - "Where are folder zips stored?"
#   - "How long is a folder zip kept?"
#   - "folder zip job stopped unexpectedly"
# depends_on: ["design.folder-zip-download~958d20c9"]
# @scry.entry.end
"""Folder zip job records: start, read, cancel, delete, expire."""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from agent.lib.inbox_write import write_message_file

_log = logging.getLogger(__name__)

RETENTION_S = 24 * 3600
#: A queued job whose process has not written its pid by now never started.
START_GRACE_S = 30
ACTIVE = ("queued", "counting", "building")
JOB_ID_RE = re.compile(r"^[0-9a-f]{16}$")


def _zips_path(root: Path) -> Path:
    base = os.environ.get("REFLECT_ZIP_DIR") or os.path.expanduser("~/.local/state/reflect/zips")
    return Path(base) / hashlib.sha1(str(root.resolve()).encode()).hexdigest()[:10]


def zips_dir(root: Path) -> Path:
    d = _zips_path(root)
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    return d


def job_id(rel: str) -> str:
    """One job per folder, so its id is the folder's path."""
    return hashlib.sha1(rel.encode()).hexdigest()[:16]


def _file(root: Path, job: str, suffix: str) -> Path:
    return zips_dir(root) / f"{job}{suffix}"


@contextlib.contextmanager
def locked(root: Path):
    """Serialises record changes between the dashboard, jobs and the sweep."""
    with open(zips_dir(root) / "jobs.lock", "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def load(root: Path, job: str) -> dict | None:
    if not JOB_ID_RE.match(job):
        return None
    try:
        return json.loads(_file(root, job, ".json").read_text())
    except (OSError, ValueError):
        return None


def save(root: Path, rec: dict) -> None:
    write_message_file(_file(root, rec["id"], ".json"), json.dumps(rec))


def running(root: Path, job: str) -> bool:
    """True while the job's process holds its run lock."""
    try:
        with open(_file(root, job, ".run"), "a") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except OSError:
        return False
    return False


def view(root: Path, rec: dict, now: float | None = None) -> dict:
    """The record as readers see it: a dead build is failed, an expired zip
    is gone, and ``seen`` says a window has shown this build's result."""
    now = now or time.time()
    out = dict(rec)
    if out["state"] in ACTIVE and not running(root, out["id"]):
        # Read again: the job may have finished between the two reads.
        out = dict(load(root, out["id"]) or out)
        started = out.get("started")
        if out["state"] in ACTIVE and (started or now - out["created_at"] > START_GRACE_S):
            out.update(state="failed", error="The build stopped unexpectedly.", finished_at=now)
    kept = out.get("kept")
    if kept and (now >= kept["expires_at"] or not (zips_dir(root) / kept["file"]).is_file()):
        out["kept"] = None
    out["seen"] = seen(root, out["id"], out["build"])
    return out


def get(root: Path, job: str) -> dict | None:
    rec = load(root, job)
    return view(root, rec) if rec else None


def all_jobs(root: Path) -> list[dict]:
    recs = (load(root, p.stem) for p in sorted(zips_dir(root).glob("*.json")))
    return [view(root, r) for r in recs if r]


def launch(root: Path, job: str, build: int) -> None:
    """Start the build in a process that outlives this one."""
    cmd = [sys.executable, "-m", "agent.dashboard.core.folder_zip_run", str(root), job]
    env = [f"--setenv={k}={os.environ[k]}" for k in
           ("REFLECT_ZIP_DIR", "REFLECT_ZIP_RESERVE_BYTES", "REFLECT_SECRETS_DIR") if k in os.environ]
    unit = ["systemd-run", "--user", "--collect", "--quiet", "--nice=15",
            f"--unit=reflect-folder-zip-{job}-{build}-{int(time.time())}",
            f"--working-directory={root}", *env, "--", *cmd]
    try:
        if subprocess.run(unit, capture_output=True, timeout=10).returncode == 0:
            return
    except (OSError, subprocess.TimeoutExpired):
        pass
    _log.warning("systemd-run is not available; the zip build runs as a child process")
    subprocess.Popen(cmd, cwd=root, start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def request(root: Path, rel: str, name: str) -> dict:
    """Start a build of the folder, or answer the one already running."""
    job = job_id(rel)
    with locked(root):
        old = load(root, job)
        cur = view(root, old) if old else None
        if cur and cur["state"] in ACTIVE:
            return cur
        rec = {"id": job, "path": rel, "name": name, "state": "queued",
               "build": (old["build"] + 1) if old else 1, "created_at": time.time(),
               "started": False, "finished_at": None, "error": None, "need_bytes": None,
               "free_bytes": None, "files_total": 0, "bytes_total": 0, "bytes_done": 0,
               "kept": cur["kept"] if cur else None}
        for suffix in (".cancel", ".seen"):
            _file(root, job, suffix).unlink(missing_ok=True)
        save(root, rec)
    launch(root, job, rec["build"])
    return get(root, job) or rec


def cancelled(root: Path, job: str) -> bool:
    return _file(root, job, ".cancel").exists()


def cancel(root: Path, job: str) -> dict | None:
    """Ask the build to stop. A kept zip from before stays."""
    with locked(root):
        rec = load(root, job)
        if rec is None or rec["state"] not in ACTIVE:
            return view(root, rec) if rec else None
        _file(root, job, ".cancel").touch()
        rec.update(state="cancelled", finished_at=time.time())
        save(root, rec)
    return view(root, rec)


def seen(root: Path, job: str, build: int) -> bool:
    try:
        return _file(root, job, ".seen").read_text() == str(build)
    except OSError:
        return False


def mark_seen(root: Path, job: str, build: int) -> None:
    rec = load(root, job)
    if rec and rec["build"] == build:
        _file(root, job, ".seen").write_text(str(build))


def delete_zip(root: Path, job: str) -> bool:
    """Delete a folder's kept zip (the disk guard's list)."""
    with locked(root):
        rec = load(root, job)
        if not rec or not rec.get("kept"):
            return False
        (zips_dir(root) / rec["kept"]["file"]).unlink(missing_ok=True)
        rec["kept"] = None
        save(root, rec)
    return True


def sweep_if_any(root: Path) -> None:
    """The dispatcher tick's sweep. Does nothing before the first zip, and
    never raises: a tick does more than this."""
    try:
        if _zips_path(root).is_dir():
            sweep(root)
    except Exception:  # noqa: BLE001
        _log.warning("folder zip sweep failed", exc_info=True)


def sweep(root: Path, now: float | None = None) -> int:
    """Delete zips past their 24 hours, partial files of dead builds, and
    records with nothing left to show. Returns the number of zips deleted."""
    now = now or time.time()
    d = zips_dir(root)
    deleted = 0
    with locked(root):
        for path in d.glob("*.json"):
            rec = load(root, path.stem)
            if not rec:
                continue
            kept = rec.get("kept")
            if kept and now >= kept["expires_at"]:
                (d / kept["file"]).unlink(missing_ok=True)
                rec["kept"] = None
                save(root, rec)
                deleted += 1
            if running(root, rec["id"]):
                continue
            for part in d.glob(f"{rec['id']}-*.partial"):
                part.unlink(missing_ok=True)
            done_at = rec.get("finished_at") or rec["created_at"]
            old = now - done_at >= (RETENTION_S if rec["state"] == "failed" else 600)
            if not rec.get("kept") and old:
                for suffix in (".json", ".run", ".cancel", ".seen"):
                    _file(root, rec["id"], suffix).unlink(missing_ok=True)
    return deleted
