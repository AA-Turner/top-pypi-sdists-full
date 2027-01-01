# @scry.entry
# id: code.dashboard-folder-zip-run~67ad951c
# kind: code
# status: active
# weight: 0.55
# tags: ["topic:dashboard", "dashboard", "topic:zip", "zip",
#        "topic:notifications", "notifications", "topic:jobs", "jobs"]
# summary: >
#   The process that builds one folder zip (python -m
#   agent.dashboard.core.folder_zip_run <root> <job>): one build at a time,
#   reuse of an unchanged folder's zip, progress in the job record, and who
#   is told. Every built or failed zip leaves a broadcast inbox message (a
#   report would push the phone); the push goes only when no window says it
#   showed the result within 15 s. A cancel tells nobody. Also: Your
#   download is ready, push after 15 seconds, notify_originators.
# rationale: >
#   The build must outlive a dashboard restart, and the notice must not push
#   a phone while the person is looking at the result.
# applies: >
#   changing the zip ready notice, debugging a missing or unwanted push for a
#   folder zip
# seeded_questions:
#   - "When does a finished zip send a phone push?"
#   - "Why is the zip ready message a broadcast?"
#   - "folder zip build process"
# depends_on: ["design.folder-zip-download~958d20c9"]
# @scry.entry.end
"""Build one folder zip, then tell the originator."""
from __future__ import annotations

import fcntl
import hashlib
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from agent.dashboard.core import folder_zip as fz
from agent.dashboard.core import folder_zip_jobs as jobs
from agent.dashboard.core import fs as core

_log = logging.getLogger(__name__)

SEEN_WAIT_S = 15.0
LISTED = 30


def _size_text(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


class _Job:
    def __init__(self, root: Path, rec: dict):
        self.root, self.rec = root, rec
        self._saved = 0.0

    def check(self) -> None:
        if jobs.cancelled(self.root, self.rec["id"]):
            raise fz.Cancelled

    def save(self, **fields) -> None:
        with jobs.locked(self.root):
            self.check()  # a cancel already wrote the record
            self.rec.update(fields)
            jobs.save(self.root, self.rec)
        self._saved = time.monotonic()

    def progress(self, done: int) -> None:
        self.rec["bytes_done"] = done
        if time.monotonic() - self._saved >= 1.0:
            self.save()


def _wait_turn(job: _Job, fh) -> None:
    while True:
        job.check()
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            time.sleep(0.5)


def _sha256(path: Path, job: _Job) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(fz.CHUNK):
            job.check()
            h.update(chunk)
    return h.hexdigest()


def _build(job: _Job) -> bool:
    """Make the zip. False when an unchanged folder's zip is reused."""
    root, rec = job.root, job.rec
    found = core.resolve(root, rec["path"])
    if found is None or not found[0].is_dir():
        raise FileNotFoundError("The folder is gone.")
    d = jobs.zips_dir(root)
    job.save(state="counting")
    plan = fz.walk(found[0], job.check)
    sig = fz.signature(plan)
    kept = rec.get("kept")
    if kept and kept["signature"] == sig and (d / kept["file"]).is_file():
        job.save(state="done", finished_at=time.time(), files_total=len(plan.files),
                 bytes_total=plan.total, bytes_done=plan.total)
        return False
    job.save(state="building", files_total=len(plan.files), bytes_total=plan.total)
    name = f"{rec['id']}-{rec['build']}.zip"
    part = d / f"{name}.partial"
    try:
        left_out = fz.write(plan, rec["name"], part, check=job.check, progress=job.progress)
        digest = _sha256(part, job)
        now = time.time()
        new = {"build": rec["build"], "file": name, "signature": sig, "sha256": digest,
               "size": part.stat().st_size, "files": len(plan.files),
               "left_out_count": len(left_out),
               "left_out": [{"path": p, "reason": why} for p, why in left_out[:200]],
               "built_at": now, "expires_at": now + jobs.RETENTION_S}
        part.replace(d / name)
        job.save(state="done", finished_at=now, bytes_done=plan.total, kept=new)
    finally:
        part.unlink(missing_ok=True)
    if kept and kept["file"] != name:
        (d / kept["file"]).unlink(missing_ok=True)
    return True


def _folder_url(rel: str) -> str:
    return "/fs/" + quote(rel)


def _message(root: Path, rec: dict) -> tuple[str, str]:
    """(subject, body) of the inbox message for a built or failed zip."""
    from agent.lib.dashboard_url import dashboard_url  # noqa: PLC0415

    name, link = rec["name"], dashboard_url(root).rstrip("/") + _folder_url(rec["path"])
    if rec["state"] == "failed":
        return (f"Download zip failed: {name}",
                f"The zip of **{name}/** was not made. {rec['error']}\n\n"
                f"[Open the folder and try again]({link})\n")
    kept = rec["kept"]
    until = datetime.fromtimestamp(kept["expires_at"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    body = (f"**{name}/** is ready to download: {kept['files']:,} files, "
            f"{_size_text(kept['size'])}. It is kept until {until}.\n\n"
            f"[Open the folder]({link})\n")
    if kept["left_out_count"]:
        rows = "".join(f"- `{x['path']}` ({x['reason']})\n" for x in kept["left_out"][:LISTED])
        more = kept["left_out_count"] - min(LISTED, len(kept["left_out"]))
        body += f"\nLeft out ({kept['left_out_count']}):\n\n{rows}"
        if more > 0:
            body += f"- and {more} more, listed in LEFT-OUT.txt inside the zip\n"
    return f"Your download is ready: {name}", body


def send_inbox(root: Path, rec: dict) -> None:
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415

    subject, body = _message(root, rec)
    out = send_to_track("originator", body, tracks_dir=root / "agent" / "runtime" / "tracks",
                        sender="reflect-worker", kind="broadcast", subject=subject,
                        ask_id="", question=False, autofill_reply=False)
    if not out.get("ok"):
        _log.error("zip inbox message refused: %s", out.get("message"))


def send_push(root: Path, rec: dict) -> None:
    from agent.lib import push_events  # noqa: PLC0415

    if rec["state"] == "failed":
        title, body = "Download zip failed", f"{rec['name']}/: {rec['error']}"
    else:
        kept = rec["kept"]
        title = "Your download is ready"
        body = f"{rec['name']}/: {kept['files']:,} files, {_size_text(kept['size'])}"
    push_events.notify_originators(root, "zip", title, body, _folder_url(rec["path"]),
                                   collapse_id=f"zip:{rec['id']}", source=body)


def notify(job: _Job, built: bool) -> None:
    """Inbox for every finished zip; a push only if no window showed it."""
    root, rec = job.root, job.rec
    if built or rec["state"] == "failed":
        try:
            send_inbox(root, rec)
        except Exception:  # noqa: BLE001 - the push still goes
            _log.exception("zip inbox message failed")
    deadline = time.monotonic() + SEEN_WAIT_S
    while not jobs.seen(root, rec["id"], rec["build"]):
        if time.monotonic() >= deadline:
            send_push(root, rec)
            return
        time.sleep(0.5)


def run(root: Path, job_id: str) -> None:
    rec = jobs.load(root, job_id)
    if rec is None or rec["state"] != "queued":
        return
    job = _Job(root, rec)
    d = jobs.zips_dir(root)
    with open(d / f"{job_id}.run", "a") as alive:
        fcntl.flock(alive, fcntl.LOCK_EX)
        built = True
        try:
            job.save(started=True)
            jobs.sweep(root)
            with open(d / "build.lock", "a") as turn:
                _wait_turn(job, turn)
                built = _build(job)
        except fz.Cancelled:
            return
        except fz.NoSpace as e:
            _fail(job, f"Not enough disk space: the zip needs {_size_text(e.need)} and "
                       f"{_size_text(e.free)} is free for it.", need_bytes=e.need, free_bytes=e.free)
        except FileNotFoundError as e:
            _fail(job, str(e))
        except Exception:  # noqa: BLE001
            _log.exception("zip build failed for %s", rec["path"])
            _fail(job, "The build failed.")
    if job.rec["state"] in ("done", "failed"):
        notify(job, built)


def _fail(job: _Job, error: str, **fields) -> None:
    try:
        job.save(state="failed", error=error, finished_at=time.time(), **fields)
    except fz.Cancelled:
        pass


def main(argv: list[str] | None = None) -> None:
    root, job_id = (argv or sys.argv[1:])[:2]
    logging.basicConfig(level=logging.INFO)
    run(Path(root), job_id)


if __name__ == "__main__":
    main()
