"""`cmpnd feedback`: feedback about Cmpnd itself, sent to the Cmpnd team.

Feedback on a program's output goes through `cmpnd assessments create`.
"""

from __future__ import annotations

import importlib.metadata
import json
from typing import Any

from .. import api_client

DISABLED_MESSAGE = "This Cmpnd does not accept feedback."

FEEDBACK_DESCRIPTION = (
    "Send feedback about Cmpnd to the Cmpnd team. For feedback on a program's output, use `cmpnd assessments create`."
)


def _route_unmounted(err: api_client.CliError) -> bool:
    """Whether the server has no feedback route, which a server without a database leaves out."""
    return err.error_code == "route_not_found"


def _client_version() -> str:
    try:
        return importlib.metadata.version("cmpnd")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


def cmd_feedback(client: api_client.ApiClient, args: Any) -> None:
    kind, text = ("problem", args.problem) if args.problem is not None else ("idea", args.idea)
    body = {"kind": kind, "text": text, "client_version": _client_version()}
    try:
        stored = client.post("/api/v1/product-feedback", json=body)
    except api_client.CliError as err:
        if _route_unmounted(err):
            raise api_client.CliError(DISABLED_MESSAGE) from err
        raise
    if getattr(args, "json", False):
        print(json.dumps(stored, indent=2, default=str))
        return
    print(stored["message"])
