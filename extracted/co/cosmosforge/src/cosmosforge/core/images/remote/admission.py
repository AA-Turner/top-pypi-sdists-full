"""Bound Docker image preparation across worker processes on one service host."""

import fcntl
import hashlib
import logging
import os
import re
import shutil
from contextlib import ExitStack, contextmanager
from time import monotonic, sleep

from cosmosforge import config


class ImagePublished(Exception):
    """The requested image became available while waiting for admission."""


def _wait_lock(stream, published):
    if published is None:
        fcntl.flock(stream, fcntl.LOCK_EX)
        return
    while True:
        if published.is_file():
            raise ImagePublished
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            sleep(1)


@contextmanager
def build_slot(env, limit=4, *, pipeline=False, disk_floor_gb=0, role=None, published=None):
    if type(limit) is not int or not 1 <= limit <= 32:
        raise ValueError("max_concurrent_builds must be an integer between 1 and 32")
    if type(disk_floor_gb) is not int or disk_floor_gb < 0:
        raise ValueError("local_disk_reserve_gib must be a nonnegative integer")
    # Review and rollout configurations sharing a daemon must share this key
    # and limit. File locks survive worker-generation switches, not crashes.
    endpoint = env["DOCKER_HOST"] if env is not None else "local"
    key = hashlib.sha256(endpoint.encode()).hexdigest()[:24] if env is not None else "local"
    if pipeline:
        key += "-pipeline"
        limit *= 2
    directory = config.SERVER_ROOT / "image-cache" / "build-slots" / key
    directory.mkdir(parents=True, exist_ok=True)
    # Let only one waiter scan slots. Other processes block in the kernel
    # instead of repeatedly racing older waiters every half second. Release
    # the entrance before building so multiple slots still run concurrently.
    with ExitStack() as acquired:
        with ExitStack() as queue:
            # Queue only one representative per run for task admission.
            # The representative releases both gates as soon as it owns a
            # permit. A lone run can still occupy every slot.
            run = os.environ.get("COSMOSFORGE_BUILD_RUN", "")
            if pipeline and re.fullmatch(r"[a-zA-Z0-9_-]{1,96}", run):
                turn = queue.enter_context((directory / f"turn-{run}.lock").open("a"))
                _wait_lock(turn, published)
            if env is None and not pipeline and role:
                index, capacity = _paired_slot(directory, limit, acquired, disk_floor_gb, role)
            else:
                entrance = queue.enter_context((directory / "entrance.lock").open("a"))
                _wait_lock(entrance, published)
                options = {"published": published} if published is not None else {}
                index, capacity = _acquire_slot(directory, limit, acquired, endpoint, disk_floor_gb, **options)
        yield {"pool": key, "index": index + 1, "limit": capacity}


def _paired_slot(directory, limit, acquired, floor, role):
    # One contender per queue. A lock doubles as a crash-safe demand signal.
    # Keep the legacy entrance and numbered locks shared with draining workers.
    verifier = role == "verifier"
    own, other = directory / "agent.queue", directory / "verifier.queue"
    if verifier:
        own, other = other, own
    with own.open("a") as leader, other.open("a") as peer:
        fcntl.flock(leader, fcntl.LOCK_EX)
        while True:
            with (directory / "entrance.lock").open("a") as entrance:
                fcntl.flock(entrance, fcntl.LOCK_EX)
                turn = directory / "next-role"
                try:
                    position = int(turn.read_text()) % 3
                except (ValueError, FileNotFoundError):
                    position = 0
                # Two agent starts and one verifier start per contention cycle.
                # Uncontested grants leave the next opportunity to the peer.
                preferred = (position == 2) == verifier
                if not preferred:
                    try:
                        fcntl.flock(peer, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        pass
                    else:
                        fcntl.flock(peer, fcntl.LOCK_UN)
                        preferred = True
                if preferred:
                    slot = _acquire_slot(directory, limit, acquired, "local", floor, once=True)
                    if slot:
                        turn.write_text(str(0 if verifier else min(position + 1, 2)))
                        return slot
            sleep(0.25)


def _local_capacity(limit, floor):
    if not floor:
        return limit
    free_gib = shutil.disk_usage("/var/lib/docker").free // (1 << 30)
    # Allow one more concurrent build for each 3 GiB above the reserve.
    return max(0, min(limit, (free_gib - floor) // 3))


def _acquire_slot(directory, limit, acquired, endpoint, disk_floor_gb, *, once=False, published=None):
    next_notice = started = monotonic()
    while True:
        if published is not None and published.is_file():
            raise ImagePublished
        capacity = _local_capacity(limit, disk_floor_gb)
        # A shrinking pool can have busy high-numbered slots. Count them
        # before admitting any replacement, without evicting running builds.
        free = 0
        for index in range(limit) if capacity else ():
            with ExitStack() as candidate:
                lock = candidate.enter_context((directory / f"{index}.lock").open("a"))
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                # The shared entrance prevents another waiter taking a slot
                # during this scan. Active builders can only release slots.
                free += 1
                if free > limit - capacity:
                    acquired.enter_context(candidate.pop_all())
                    return index, capacity
        if once:
            return None
        now = monotonic()
        if now >= next_notice:
            logging.getLogger(__name__).info(
                "Waiting for Docker image preparation capacity: endpoint=%s limit=%s capacity=%s waited=%.0fs",
                endpoint, limit, capacity, now - started)
            next_notice = now + 30
        # Waiting does not consume the task's build timeout. Attempt process
        # cancellation releases these locks automatically, including on SIGKILL.
        sleep(0.5)
