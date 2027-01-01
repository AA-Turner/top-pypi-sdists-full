"""How every entry point starts — the CLI, the MCP server and the API run the same sequence: `.env`, then observability, then the composition root; and how they open a project on disk."""

from __future__ import annotations

from pathlib import Path

from action_platform.core import extensions, wiring
from action_platform.core.config import Config
from action_platform.core.facade import ActionPlatform
from action_platform.core.flow.local.repository import Repository
from action_platform.core.scaffold.existing import ci_in_repository, source_host_of
from action_platform.plugins import registry
from action_platform.providers import builtin
from action_platform.runtime.env import load
from action_platform.runtime.observability import observe
from action_platform.runtime.settings import Settings, settings


def bootstrap(
    component: str,
    version: str | None = None,
    env_file: Path | None = None,
) -> Settings:
    """Load `env_file` (default: `.env` in the working directory) for what the shell did not set, start Sentry as `component`, and hand back the settings read from that environment."""
    load(env_file)
    observe(component, settings.observability, version=version)
    wiring.compose()

    return settings


def project(root: Path | None = None) -> ActionPlatform:
    """The facade for the project at `root` (default: the working directory), configured from what its git remote and its files say: the code host and the CI. What the platform keeps of an app is read and run there."""
    root = root or Path.cwd()
    kind, repo, base_url = source_host_of(Repository(root).remote_url())
    found = ci_in_repository(root)
    tables = {
        "project": {"name": root.name, "ci": found[0] if found else "none"},
        "source_host": {"kind": kind, "repo": repo, "base_url": base_url or None},
    }

    return ActionPlatform(config=Config.from_dict(tables), repo_root=root)


def compose() -> None:
    """The composition root: hand the core the providers the package ships and the installed plugins as its extensions. `core.wiring.compose` runs it once — from `bootstrap()`, or on the first build or extension the core needs."""
    builtin.register()

    if not extensions.provided():
        extensions.provide(registry.installed)
