"""Is a `probe` the one Probe installed itself (`npx -y probe-research@latest`, the updater), in uv's tools folder? Reads
files only: every `probe` command asks, and `uv` takes a process."""

from __future__ import annotations

import json
import os
import sys

#: Twins of `shared/updates/installs`'s names, which this layer never imports.
TOOL_NAME = "probe-research"
VERSIONS_DIRNAME = "probe-versions"
ACTIVE_NAME = "active.json"
UV_RECEIPT = "uv-receipt.toml"


def find_install_folder(prefix: str) -> str | None:
    """The folder of the own install that made this environment, with uv's tools and each version in it: one for each
    UV_TOOL_DIR. None for any other environment."""
    env = os.path.realpath(prefix)
    above = os.path.dirname(os.path.dirname(env))
    if os.path.basename(env) != TOOL_NAME:
        return None
    if os.path.basename(above) == VERSIONS_DIRNAME:
        return os.path.dirname(above)
    return above if os.path.isfile(os.path.join(env, UV_RECEIPT)) else None


def is_own_folder(prefix: str) -> bool:
    """Did Probe's own install make this environment, whether or not it runs it now?"""
    return find_install_folder(prefix) is not None


def is_own_install(prefix: str | None = None) -> bool:
    """Is the environment `prefix` (default: this process's) Probe's own install, and the version it runs now? A version
    folder is while the tool path beside `active.json` names it; uv's own folder, before the first update, always."""
    env = os.path.realpath(sys.prefix if prefix is None else prefix)
    if not is_own_folder(env):
        return False
    versions = os.path.dirname(os.path.dirname(env))  # probe-versions/<version>/probe-research
    if os.path.basename(versions) != VERSIONS_DIRNAME:
        return True
    try:
        with open(os.path.join(versions, ACTIVE_NAME), encoding="utf-8") as handle:
            tools = json.load(handle)["tools"]
        return os.path.realpath(os.path.join(tools, TOOL_NAME)) == env
    except (OSError, ValueError, KeyError, TypeError):
        return False
