"""Best-effort activity markers for the read-only monitor."""

import json
import os
from contextlib import contextmanager, suppress
from contextvars import ContextVar
from pathlib import Path
from time import time
from uuid import uuid4

from cosmosforge import config

_current = ContextVar("image_preparation", default=None)


def process_start(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return fields[19] if fields[0] != "Z" else None


class Activity:
    def __init__(self, role, image, slot):
        self.pid = os.getpid()
        self.path = config.SERVER_ROOT / "image-cache" / "activity" / f"{self.pid}-{uuid4().hex}.json"
        self.data = {
            "pid": self.pid, "process_start": process_start(self.pid), "started_at": time(),
            "owner": os.environ.get("COSMOSFORGE_BUILD_OWNER"),
            "run": os.environ["COSMOSFORGE_BUILD_RUN"],
            "task": os.environ.get("COSMOSFORGE_BUILD_TASK"),
            "job": os.environ.get("COSMOSFORGE_BUILD_JOB"),
            "workload": os.environ.get("COSMOSFORGE_BUILD_WORKLOAD"),
            "role": role, "image": image, "slot": slot,
        }

    def update(self, phase, log=None, offset=0):
        self.write({"phase": phase, "log": str(log.absolute()) if log else None,
                    "offset": offset, "phase_at": time()})

    def write(self, state):
        self.state = state
        temp = self.path.with_suffix(".tmp")
        with suppress(OSError):
            temp.write_text(json.dumps({**self.data, **state}))
            temp.replace(self.path)


@contextmanager
def track(role=None, image=None, slot=None, *, phase="Checking cache"):
    if not os.environ.get("COSMOSFORGE_BUILD_RUN") or _current.get() is not None:
        yield
        return
    try:
        activity = Activity(role, image, slot)
        activity.path.parent.mkdir(mode=0o750, parents=True, exist_ok=True)
    except OSError:
        yield
        return
    activity.update(phase)
    token = _current.set(activity)
    try:
        yield
    finally:
        _current.reset(token)
        with suppress(OSError):
            activity.path.unlink(missing_ok=True)


def active():
    return _current.get() is not None


@contextmanager
def phase(label, log=None):
    activity = _current.get()
    if activity is None:
        yield
        return
    offset = 0
    if log is not None:
        with suppress(OSError):
            offset = log.stat().st_size
    previous = activity.state
    activity.update(label, log, offset)
    try:
        yield
    finally:
        activity.write(previous)
