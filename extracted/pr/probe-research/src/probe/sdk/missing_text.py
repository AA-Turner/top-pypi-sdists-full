"""the one stderr line that says a new run, project or experiment has no name, description or group, and how to set it.
Probe writes neither.
Beside `client/`, not in it: the CLI's start imports this, and must not load the client and its wire models."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from typing import Any

from probe.foundation.compat.compat import StrEnum


class NamedKind(StrEnum):
    """What a hint can be about. An experiment has no description: its question is asked for at create. Only a project
    has a group."""

    RUN = "run"
    PROJECT = "project"
    EXPERIMENT = "experiment"


class TextStands(StrEnum):
    """The server's 409 codes for text somebody gave since the row was read (`app/runs/api/patch.py`,
    `app/projects/writes/patch.py`)."""

    NAME_CHANGED = "NAME_CHANGED"
    NAME_KEPT = "NAME_IS_KEPT"
    DESCRIPTION_KEPT = "DESCRIPTION_IS_KEPT"
    PROJECT_DESCRIPTION_CHANGED = "DESCRIPTION_CHANGED"
    PROJECT_GROUP_CHANGED = "GROUP_CHANGED"


class TextField(StrEnum):
    NAME = "name"
    DESCRIPTION = "description"
    GROUP = "group"


PLACEHOLDERS = {TextField.NAME: '--name "<title>"', TextField.DESCRIPTION: '--description "<what it tests>"',
                 TextField.GROUP: '--group "<topic>"'}


def has_no_name(row: Mapping[str, Any]) -> bool:
    """The one rule: blank, or still the slug and nobody typed it. A library's own name (`trial-3`) is a name."""
    name = str(row.get("name") or "").strip()
    return not name or (name == row.get("slug") and not row.get("name_customized"))


def find_missing_text(kind: NamedKind, row: Mapping[str, Any]) -> list[TextField]:
    """What `row`, as the server returned it, still lacks. A field an older server does not return is not judged."""
    missing = [TextField.NAME] if "name" in row and has_no_name(row) else []
    if kind is not NamedKind.EXPERIMENT and "description" in row and not str(row["description"] or "").strip():
        missing.append(TextField.DESCRIPTION)
    if kind is NamedKind.PROJECT and "group" in row and not str(row["group"] or "").strip():
        missing.append(TextField.GROUP)
    return missing


def describe_missing_text(kind: NamedKind, ref: str, missing: list[TextField]) -> str:
    """The line for `missing` (never empty): what is not there, and the command that sets it."""
    them = "them" if len(missing) > 1 else "it"
    options = " ".join(PLACEHOLDERS[field] for field in missing)
    lacks = " or ".join(filter(None, [", ".join(missing[:-1]), missing[-1]]))
    return f"probe: this {kind} has no {lacks}. Set {them}: probe {kind} set {ref} {options}"


def say_missing_text(kind: NamedKind, row: Mapping[str, Any] | None, *, only: TextField | None = None) -> None:
    """Print the line on stderr when `row` lacks something (``only``: that field alone). Never raises: a hint is no
    reason to fail a create or a training job. A run is named by its id, the rest by slug."""
    try:
        if not row:
            return
        missing = [field for field in find_missing_text(kind, row) if only is None or field is only]
        ref = row.get("id") if kind is NamedKind.RUN else row.get("slug") or row.get("id")
        if missing and ref and can_set_text():
            print(describe_missing_text(kind, str(ref), missing), file=sys.stderr, flush=True)
    except Exception:  # noqa: BLE001 -- see above
        return


def can_set_text(env: Mapping[str, str] | None = None) -> bool:
    """Would the hinted command go through here? Not from a chat whose daemon records (the daemon names things there),
    nor from one where the agent's own writes are refused (`off`, `read`, inline never opened). The daemon itself may."""
    from . import agent_session, session_marker

    environ = os.environ if env is None else env
    if environ.get(agent_session.DAEMON_SESSION_ENV):
        return True
    session_id = agent_session.session_id_from_env(env)
    if not session_id or not session_marker.valid_session_id(session_id):
        return True
    state = session_marker.session_state(session_id)
    return state is None or session_marker.is_agent_recording(session_id, state)
