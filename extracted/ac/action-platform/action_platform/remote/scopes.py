"""One scope of an app, found by its name among the scopes the platform lists, and the proxy options a change to it sends."""

from __future__ import annotations

from action_platform.core.exception import ActionPlatformError
from action_platform.remote.schemas import ScopeProxy, ScopeRow

DEFAULT_PROTOCOL = "default"


def find(rows: list[ScopeRow], name: str) -> ScopeRow:
    """The scope called `name`."""
    found = next((r for r in rows if r.name == name), None)

    if found is None:
        raise ActionPlatformError(f"no scope {name!r}: scopes_list shows them")

    return found


def changed_proxy(
    current: ScopeProxy,
    protocol: str | None,
    connect_timeout: int | None,
    response_timeout: int | None,
) -> ScopeProxy | None:
    """`current` with what is given: `default` and a timeout of 0 clear an option, None keeps it; None when nothing is given."""
    given = {
        "protocol": "" if protocol == DEFAULT_PROTOCOL else protocol,
        "connect_timeout": connect_timeout,
        "response_timeout": response_timeout,
    }
    changes = {name: value for name, value in given.items() if value is not None}

    return current.model_copy(update=changes) if changes else None
