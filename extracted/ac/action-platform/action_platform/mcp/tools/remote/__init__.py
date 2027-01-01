"""Tools that act on a hosted platform through `action-platform login`, not on the local checkout — one module per concern."""

from __future__ import annotations

from typing import Any

from action_platform.mcp.tools.remote import (
    access,
    adoption,
    agents,
    ai_fix,
    approvals,
    apps,
    bulk,
    change_runs,
    ci,
    configuration,
    connections,
    context,
    databases,
    deploy,
    directory,
    domains,
    events,
    feedback,
    flow,
    freezes,
    github,
    hub,
    job_cancel,
    jobs,
    live,
    matrix,
    metrics,
    next_actions,
    notes,
    observe,
    plugins,
    protection,
    release_notes,
    repository,
    secrets,
    security,
)
from action_platform.remote.client import Remote

MODULES = (
    directory,
    context,
    notes,
    agents,
    events,
    apps,
    flow,
    bulk,
    configuration,
    deploy,
    job_cancel,
    freezes,
    approvals,
    ci,
    protection,
    security,
    metrics,
    observe,
    ai_fix,
    change_runs,
    release_notes,
    adoption,
    matrix,
    access,
    github,
    hub,
    live,
    secrets,
    domains,
    databases,
    repository,
    plugins,
    feedback,
    next_actions,
)

INTERNAL = (jobs, connections)


def register(mcp: Any, remote: Remote, admin: bool = False) -> None:
    for module in (*MODULES, *INTERNAL) if admin else MODULES:
        module.register(mcp, remote)
