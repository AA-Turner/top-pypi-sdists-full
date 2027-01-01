"""External provider discovery via entry_points."""

from __future__ import annotations

from importlib.metadata import EntryPoint, entry_points
from threading import Lock

from action_platform.core import extensions

_lock = Lock()
_read: dict[str, tuple[tuple[EntryPoint, str], ...]] = {}


def _shipped(group: str) -> tuple[tuple[EntryPoint, str], ...]:
    """Every entry point of `group` with the distribution that ships it, read from the disk once until `forget`."""
    with _lock:
        if group not in _read:
            _read[group] = tuple(
                (ep, getattr(getattr(ep, "dist", None), "name", "") or "")
                for ep in entry_points(group=group)
            )

        return _read[group]


def forget() -> None:
    """Read the entry points from the disk again: the plugin registry calls it whenever it looks for plugins. It waits for a read under way, so what that one found is dropped too."""
    with _lock:
        _read.clear()


def load_providers(group: str) -> dict[str, type]:
    """Every entry point of `group`, minus those shipped by a plugin the user disabled."""
    off = extensions.current().disabled_packages()

    return {ep.name: ep.load() for ep, package in _shipped(group) if package not in off}


def provider_packages(group: str) -> dict[str, str]:
    """The distribution that ships each entry point of `group`, minus those the user disabled."""
    off = extensions.current().disabled_packages()
    found = {ep.name: package for ep, package in _shipped(group)}

    return {name: package for name, package in found.items() if package not in off}


def load_source_hosts() -> dict[str, type]:
    return load_providers("action_platform.source_host")


def load_ci_runners() -> dict[str, type]:
    return load_providers("action_platform.ci_runner")


def load_deploy_targets() -> dict[str, type]:
    return load_providers("action_platform.deploy_target")


def load_release_strategies() -> dict[str, type]:
    return load_providers("action_platform.release_strategy")


def load_changelog_renderers() -> dict[str, type]:
    return load_providers("action_platform.changelog")


def load_ai_providers() -> dict[str, type]:
    return load_providers("action_platform.ai_provider")


def load_secret_backends() -> dict[str, type]:
    return load_providers("action_platform.secret_backend")
