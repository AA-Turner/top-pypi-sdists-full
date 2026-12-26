"""Where this CLI release keeps the plugins it ships: the Probe service runs its hook routes from them
(`service.hooks.proxy.copies`), and a chat turned on midway starts its recorder from them. Stdlib only."""

from __future__ import annotations

import site
import sys
import sysconfig
from pathlib import Path

#: Files the folder must hold to be used: each plugin's entry points.
REQUIRED = (
    "probe/hooks/dispatch.sh",
    "probe/hooks/routes.json",
    "probe-daemon/hooks/dispatch.sh",
    "probe-daemon/hooks/routes.json",
    "probe-daemon/inline/track-work/SKILL.md",
    "probe-tap/hooks/session-start.sh",
    "probe-tap/tap/main.py",
)
#: The recorder's folder among them.
TAP_FOLDER = "probe-tap"


def is_whole(folder: Path) -> bool:
    return all((folder / rel).is_file() for rel in REQUIRED)


def find_shipped_plugins() -> Path | None:
    """The plugin folders this CLI release ships: the wheel's shared data (the
    environment's prefix, its data scheme, or the user base for `pip install
    --user`), else the checkout this code runs from. None: neither is whole."""
    data = [sys.prefix, sysconfig.get_path("data"), site.getuserbase()]
    found = [Path(d) / "share" / "probe-research" / "plugins" for d in dict.fromkeys(data) if d]
    found.append(Path(__file__).resolve().parents[4] / "plugins")
    return next((folder for folder in found if is_whole(folder)), None)


def find_shipped_tap() -> Path | None:
    """The shipped recorder: what the service runs for an agent whose own plugins carry none to load."""
    plugins = find_shipped_plugins()
    return plugins / TAP_FOLDER if plugins is not None else None
