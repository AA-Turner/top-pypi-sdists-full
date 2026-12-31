"""What a run's providers answered, as serve words it for the run's user.

Serve names the cause of each provider status it answers about: ``provider_cause`` for
the status behind a failed or paused run, and ``cause`` on each failed entry of a run's
``lm_calls``. These helpers print serve's sentences, so the CLI, the SDK and the run's
page say the same thing.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def cause_message(answer: Mapping[str, Any] | None) -> str | None:
    """The sentence serve wrote for the provider status behind ``answer``, or None."""
    if not isinstance(answer, Mapping):
        return None
    cause = answer.get("provider_cause")
    if isinstance(cause, Mapping):
        message = cause.get("message")
        if isinstance(message, str) and message:
            return message
    return None


def failed_call_lines(answer: Mapping[str, Any] | None) -> list[str]:
    """One line per model and provider status for the calls a provider refused or failed.

    A program that catches a provider's error and goes on completes, so these lines are
    how its user learns that calls failed. Empty when every call succeeded. A share serve
    marks ``resolved``, such as a refused key its user replaced, gets no line.
    """
    if not isinstance(answer, Mapping):
        return []
    calls = answer.get("lm_calls")
    if not isinstance(calls, list):
        return []
    lines: list[str] = []
    for entry in calls:
        if not isinstance(entry, Mapping):
            continue
        failed = entry.get("failed")
        if not isinstance(failed, list):
            continue
        target = str(entry.get("model") or "")
        binding = entry.get("binding")
        if binding and binding != "default-lm":
            target = f"{target} ({binding})"
        for share in failed:
            if not isinstance(share, Mapping) or share.get("resolved") is True:
                continue
            line = f"{share.get('calls')} of {entry.get('calls')} calls to {target} failed."
            status = share.get("provider_status")
            if isinstance(status, int) and not isinstance(status, bool):
                line += f" The provider answered {status}."
                cause = share.get("cause")
                if isinstance(cause, Mapping) and isinstance(cause.get("message"), str):
                    line += f" {cause['message']}"
            else:
                line += " The provider did not answer."
            lines.append(line)
    return lines
