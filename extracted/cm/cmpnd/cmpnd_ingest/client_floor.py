"""Tell the user when the server no longer supports this cmpnd release.

The server names the oldest cmpnd release it supports on every API answer, in
the ``X-Cmpnd-Minimum-Client-Version`` header. A client older than that may
still work, and the server refuses nothing for it, but the server promises
nothing either. So the first answer that names a floor above this client's
version raises an :class:`UpgradeRequiredWarning` that says how to upgrade. It
appears once per process, beside whatever the call then does.

A user who stays on an older release on purpose silences the warning with
``CMPND_NO_UPGRADE_WARNING=1`` in the environment, or in code with
``warnings.filterwarnings("ignore", category=cmpnd.UpgradeRequiredWarning)``.

The check runs as an httpx response hook (:func:`event_hooks`) on every client
the SDK builds, so no call site has to remember it. It compares against the
installed ``cmpnd`` distribution and does nothing when ``cmpnd`` is not
installed, because the floor is about ``cmpnd``. It also does nothing for a source
tree, whose version ``0.0.0+source`` names no release.
"""

from __future__ import annotations

import functools
import importlib.metadata
import os
import re
import threading
import warnings
from collections.abc import Awaitable, Callable

import httpx

from . import caller_frame, process_local, sdk_release

HEADER = "X-Cmpnd-Minimum-Client-Version"

# Set to "1" to silence the warning, matching the SDK's other switches.
SILENCE_ENV = "CMPND_NO_UPGRADE_WARNING"

_RELEASE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


class UpgradeRequiredWarning(UserWarning):
    """The server supports no cmpnd release older than the one it names."""


_warned: set[str] = set()


def _lock() -> threading.Lock:
    """This process's lock for the warned set.

    Built by the process that takes it (see ``process_local``), so a lock another
    thread held when this process was forked never blocks it.
    """
    return process_local.lock("client_floor")


@functools.cache
def _installed_version() -> str | None:
    """The installed ``cmpnd`` release, read once per process.

    Reading it scans ``sys.path`` for the distribution's metadata, and the check runs
    on every answer, most of them on the sender's loop. The release cannot change
    while the process runs.
    """
    try:
        return importlib.metadata.version("cmpnd")
    except importlib.metadata.PackageNotFoundError:
        return None


def _release(version: str) -> tuple[int, int, int] | None:
    match = _RELEASE.match(version.strip())
    if match is None:
        return None
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def check_client_floor(response: httpx.Response) -> None:
    """Warn once when the answer names a floor above this client's version."""
    floor = response.headers.get(HEADER)
    if not floor or os.environ.get(SILENCE_ENV) == "1":
        return
    mine = _installed_version()
    if mine is None or not sdk_release.is_release(mine):
        # A source tree reports 0.0.0+source. No release built it, so no upgrade fits it.
        return
    floor_release = _release(floor)
    mine_release = _release(mine)
    if floor_release is None or mine_release is None or mine_release >= floor_release:
        return
    with _lock():
        if floor in _warned:
            return
        _warned.add(floor)
    warnings.warn(
        f"cmpnd {mine} is older than the oldest release this server supports ({floor.strip()}). "
        f"Upgrade with: pip install -U cmpnd (or set {SILENCE_ENV}=1 to stay on this release quietly)",
        UpgradeRequiredWarning,
        stacklevel=caller_frame.stacklevel(),
    )


def event_hooks() -> dict[str, list[Callable[[httpx.Response], None]]]:
    """The ``event_hooks`` argument that installs the check on an httpx client."""
    return {"response": [check_client_floor]}


async def _check_client_floor_async(response: httpx.Response) -> None:
    check_client_floor(response)


def async_event_hooks() -> dict[str, list[Callable[[httpx.Response], Awaitable[None]]]]:
    """:func:`event_hooks` for an ``httpx.AsyncClient``, which awaits its hooks."""
    return {"response": [_check_client_floor_async]}
