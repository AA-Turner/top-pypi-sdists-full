"""RunCommandsMixin, Client's methods: ask a running run's script for a run kind (checkpoint, config, stop, or a kind
it declared), list a run's commands, and the producer's claim and answer (twin: app/runs/commands)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from probe.generated.api_paths import RUN_COMMAND, RUN_COMMANDS, RUN_COMMAND_CLAIM

from .... import errors
from .....generated.records import CommandKind
from ....values.run_command_words import CommandListPart


class RunCommandsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def ask_run_command(self, run_id: str, kind: CommandKind, args: dict[str, Any] | None = None, *,
                        note: str | None = None) -> dict:  # fmt: skip
        """``POST /v1/runs/{id}/commands``: ask the run's script. Answers the command, ``open`` for the script or
        ``refused`` at once with ``reason`` (the run is not running, no writer, an older SDK, no handler). A custom
        kind is ``CommandKind.CUSTOM`` with ``args={"name": ..., "payload": {...}}``."""
        if not isinstance(kind, CommandKind):
            raise TypeError(f"a command's kind is a CommandKind (CommandKind.CHECKPOINT, ...), not {kind!r}")
        body: dict[str, Any] = {"kind": kind.value, "args": args or {}}
        if note:
            body["note"] = note
        return self.transport.post(RUN_COMMANDS.format(run_ref=run_id), body)

    def list_run_commands(self, run_id: str, *, after: int | None = None, limit: int | None = None,
                          parts: Sequence[CommandListPart] = ()) -> dict:  # fmt: skip
        """``GET /v1/runs/{id}/commands``: ``{commands, seq, next_after}``, by seq after ``after``. ``parts``
        (``?with=``): ``(CommandListPart.WRITER,)`` adds ``accepts``, ``writer``, ``writer_seen_at``,
        ``writer_role`` and ``run_status``; each part is a server read, so a poll passes none. A server older than them leaves them out."""
        query: dict[str, Any] = {key: value for key, value in (("after", after), ("limit", limit)) if value is not None}
        if isinstance(parts, str):
            raise TypeError(f"parts is a list of CommandListPart (CommandListPart.WRITER, ...), not {parts!r}")
        if parts:
            query["with"] = [CommandListPart(part).value for part in parts]
        return self.transport.get(RUN_COMMANDS.format(run_ref=run_id), params=query or None)

    def claim_run_command(self, run_id: str, command_id: str, session_id: str) -> dict | None:
        """Take a command for this writer session; None when another producer took it or it ended (409)."""
        try:
            return self.transport.post(RUN_COMMAND_CLAIM.format(run_ref=run_id, command_id=command_id), {"session_id": session_id})
        except errors.RosError as exc:
            if exc.status == 409:
                return None
            raise

    def answer_run_command(self, run_id: str, command_id: str, session_id: str, *, state: str,
                           reason: str | None = None, result: dict | None = None) -> dict | None:  # fmt: skip
        """The claiming session's answer: ``done`` with its ``result``, or ``refused`` with why. Sent now; when Probe
        does not answer it is queued (None) and lands once Probe is back (outbox T9.17); a refusal raises."""
        body: dict[str, Any] = {"session_id": session_id, "state": state, "result": result or {}}
        if reason:
            body["reason"] = reason[:1024]
        return self.send("POST", RUN_COMMAND.format(run_ref=run_id, command_id=command_id), body, raise_permanent=True)
