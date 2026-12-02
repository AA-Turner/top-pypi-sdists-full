"""The experiment-status read behind ``User.get_experiment_status`` (RFC-0348 D.2).

Moved, unchanged, out of ``tracebloc/user.py``; the login check stays on
``User`` (it raises rather than returning ``None``).
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Protocol

from tracebloc.api.responses import extract_error_message
from tracebloc.exceptions import APIError
from tracebloc.utils import errors

if TYPE_CHECKING:
    import requests


class StatusClient(Protocol):
    """The one ``TraceblocClient`` call :func:`experiment_status` makes."""

    def get(self, path: str, **kwargs: Any) -> requests.Response: ...


def experiment_status(
    client: StatusClient, experiment_key: str
) -> dict[str, Any] | None:
    """A run's status dict, or ``None`` on a 404. See ``User.get_experiment_status``."""
    response = client.get(f"experiment-status/{experiment_key}/", raise_on_error=False)
    if response.status_code == 404:
        return None
    if not response.ok:
        raise APIError(response.status_code, extract_error_message(response))
    try:
        body = response.json()
        return {
            "experiment_key": body.get("experiment_key", experiment_key),
            "status": body.get("status"),
            "status_display": body.get("status_display"),
            "category": body.get("category"),
            "reason": body.get("reason"),
        }
    except (ValueError, TypeError, AttributeError, json.JSONDecodeError) as error:
        # A 2xx with a malformed / non-dict body (bad JSON, or a list /
        # null / scalar that has no ``.get``) would otherwise surface as
        # JSONDecodeError / AttributeError — outside the documented SDK
        # exception hierarchy. Normalize to APIError, matching
        # TraceblocClient.login and _map_link_response.
        raise APIError(
            response.status_code,
            f"Malformed experiment-status response body: "
            f"{errors.format_exception(error)}",
        ) from error
