"""Read-only agent activity-log reads using the owning AMS transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import AgentLogEntry

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

# The server's own default on the log route (``agents.py:get_agent_logs``), and
# the cap it clamps to server-side (``min(limit, 1000)``).
LOG_LIMIT_DEFAULT = 100
LOG_LIMIT_MAX = 1000


def _page_number(value: object, name: str, *, minimum: int, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be an integer <= {maximum}")
    return value


def _identifier(value: object, name: str) -> str:
    """Refuse a non-string ID before the path template quotes it."""

    from ..ams_admin import _path_id

    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return _path_id(value, name)


class LogsResource:
    """The one agent-activity-log read the served routes expose.

    Read-only and agent-scoped. The route takes ``limit`` and nothing else: no
    filter, no pagination token, no patient scope.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self, agent_id: str, *, limit: int = LOG_LIMIT_DEFAULT) -> list[AgentLogEntry]:
        """List an agent's recent log entries, newest first.

        ``GET /agents/{agent_id}/logs`` answers with a bare ``list[dict]`` (no
        ``response_model``, no ``total``/``limit`` envelope), so the caller echoes
        the limit it asked for itself. The route has no ``Query`` bounds: it
        clamps ``limit`` to 1000 server-side and does not reject a non-positive
        value, so the bound is enforced here before any request. An unreachable
        log store yields an empty list, which is a normal success, never an error.
        """

        limit = _page_number(limit, "limit", minimum=1, maximum=LOG_LIMIT_MAX)
        value = self._client.get(
            f"/agents/{_identifier(agent_id, 'agent_id')}/logs",
            params={"limit": limit},
        )
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of log entries")
        return [AgentLogEntry.model_validate(item) for item in value]
