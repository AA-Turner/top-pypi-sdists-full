"""Token usage of an agent session: read from the Claude Code transcript and sent to the platform without ever failing the caller."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Any

from action_platform.cli import agent_spool, session_hooks
from action_platform.cli.commands import agent_tokens
from action_platform.remote.client import Remote

FIELDS = {
    "input_tokens": "input_tokens",
    "output_tokens": "output_tokens",
    "cache_creation_input_tokens": "cache_creation_tokens",
    "cache_read_input_tokens": "cache_read_tokens",
}


def body_of(path: Path) -> dict[str, int]:
    """The session's token totals as the API takes them: the transcript's four real kinds plus what the session tool calls cost."""
    real = agent_tokens.transcript_usage(path)
    body = {FIELDS[name]: count for name, count in real.items() if name in FIELDS}
    body["recording_tokens"] = agent_tokens.scan(path).tokens

    return body


def transcript_of(key: str) -> Path | None:
    """The Claude Code transcript of the agent run `key`, when it is on this machine."""
    if not key:
        return None

    found = next((session_hooks.claude_dir() / "projects").glob(f"*/{key}.jsonl"), None)

    return found if found and found.is_file() else None


def key_of(session: str) -> str | None:
    """The agent run a platform session was opened for, from the state the start hook kept."""
    if not agent_spool.ROOT.is_dir():
        return None

    for file in agent_spool.ROOT.iterdir():
        if file.is_file() and agent_spool.read(file).get("session") == session:
            return file.name

    return None


def payload_body(payload: dict[str, Any]) -> dict[str, int] | None:
    """The totals of the transcript a hook's JSON points at, or nothing when it names none."""
    raw = payload.get("transcript_path")

    if not isinstance(raw, str) or not raw:
        return None

    path = Path(raw)

    if not path.is_file():
        return None

    with contextlib.suppress(Exception):
        return body_of(path)

    return None


def send(
    remote: Remote,
    project: str | None,
    app: str | None,
    session: str,
    body: dict[str, int] | None,
    organization: str | None = None,
) -> None:
    """Send the totals; every failure is swallowed, usage is never worth breaking a hook or a command."""
    if not body:
        return

    with contextlib.suppress(Exception):
        if project and app:
            remote.set_agent_session_usage(project, app, session, body, organization)
        else:
            remote.set_organization_agent_session_usage(session, body, organization)


def report(
    remote: Remote,
    project: str | None,
    app: str | None,
    session: str,
    organization: str | None = None,
) -> None:
    """Send the usage of the transcript this machine holds for the session, if any."""
    with contextlib.suppress(Exception):
        key = key_of(session)
        path = transcript_of(key) if key else None

        if path:
            send(remote, project, app, session, body_of(path), organization)
