#!/usr/bin/env python3
# @scry.entry
# id: code.hook-check-secret-access~fdafa226
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:secrets"
#   - "secrets"
#   - "topic:hooks"
#   - "hooks"
#   - "topic:pretooluse"
#   - "pretooluse"
#   - "scope:runtime"
#   - "runtime"
#   - "G1"
#   - "live-stripe-key"
#   - "authority"
# summary: >
#   Claude Code PreToolUse hook, the secret read guard. G1 (authority.md):
#   a Read of agent/secrets/stripe.* or stripe-* is refused unless the
#   session's track (REFLECT_TRACK) is sanctioned for that key file in
#   agent/runtime/authority_domains.py. U3: any Bash, Read, Edit, Write,
#   NotebookEdit, Grep or Glob call that names agent/secrets or
#   ~/.config/reflection/secrets is refused (exit 2) with the `reflect
#   secret` form to use instead. Registered in wake_plugins.wake_settings()
#   for track wakes and in .claude/settings.json for control sessions and
#   voice-ask forks. In-process readers (dashboard, dispatcher,
#   bin/reflect-publish, reflect secret) are not tool calls and are not
#   affected. Fails open on a bad payload or an error. Also: G1 hook, live
#   key read gate, secrets folder hook, refuse cat agent/secrets, secret
#   read guard, check_secret_access, PreToolUse exit 2, Q276, Q277, U3.
# rationale: >
#   Moves the G1 live-key Read gate out of can_use_tool, which the SDK
#   skips for allowed tools, into the one mechanism that runs in every
#   Claude session on the box (originator answer l on question 277), and
#   stops agents reading the secrets folder directly so an obedient agent
#   asked to read a secret back is refused at the moment it reaches for
#   the file (originator answer j on question 276, 2026-12-19).
# applies: >
#   reading a live Stripe key file, changing which track may read a key,
#   debugging a G1 refusal, adding a secret guard rule, registering a
#   PreToolUse hook
# seeded_questions:
#   - "Is the G1 live Stripe key gate enforced in wakes?"
#   - "Why was my Read of a stripe key refused?"
#   - "G1 PreToolUse hook live key"
#   - "check_secret_access.py hook"
# depends_on:
#   - "design.secret-read-guard~35cb14f5"
# @scry.entry.end
"""PreToolUse hook: the secret read guard.

Claude Code sends a JSON payload on stdin. Exit 0 allows the call; exit 2
refuses it and shows stderr to the model.

1. G1 (authority.md): a Read of a live Stripe key file is refused unless
   the track is the one sanctioned for that file (Q277).
2. U3: any Bash, Read, Edit, Write, NotebookEdit, Grep or Glob call that
   names agent/secrets (or ~/.config/reflection/secrets) is refused, and
   the message gives the `reflect secret` form (Q276).

Known gaps: a command that reaches the folder without naming it
(`d=agent/sec; cat ${d}rets/x`, `cd agent && cat secrets/x`, a script
that opens the file itself). The guard is a speed bump for a cooperative
agent; agent/lib/secret_redact.py backs it at the voice and email exits.
"""
from __future__ import annotations

import json
import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from agent.runtime.authority_domains import (  # noqa: E402
    LIVE_KEY_PATH_PATTERNS,
    SANCTIONED_PAYMENTS_TRACK,
    SANCTIONED_PAYMENTS_TRACKS,
)


def _candidates(path: str) -> list[str]:
    """The path as given, normalised, and with symlinks resolved."""
    out = [path]
    try:
        out.append(os.path.normpath(path))
        out.append(os.path.realpath(path))
    except (OSError, ValueError):
        pass
    return out


def _matched(path: str) -> str | None:
    """The form of `path` that names a live key file, or None."""
    for form in _candidates(path):
        if any(pat in form for pat in LIVE_KEY_PATH_PATTERNS):
            return form
    return None


def _sanctioned(form: str, track: str) -> bool:
    if not track:
        return False
    if SANCTIONED_PAYMENTS_TRACK and track == SANCTIONED_PAYMENTS_TRACK:
        return True
    return any(prefix in form and owner == track
               for prefix, owner in SANCTIONED_PAYMENTS_TRACKS.items())


def g1_read_refusal(tool_name: str, tool_input: dict, track: str) -> str | None:
    """The refusal message for a G1 Read, or None when the call may run."""
    if tool_name != "Read":
        return None
    path = str((tool_input or {}).get("file_path") or "")
    if not path:
        return None
    form = _matched(path)
    if form is None or _sanctioned(form, track):
        return None
    who = track or "this session"
    return (
        f"G1: refused. {path} is a live payment credential (authority.md "
        f"G1). Only the track sanctioned for this key file in "
        f"agent/runtime/authority_domains.py may read it, and {who} is not. "
        "Do not try another way to read it; ask the originator if the work "
        "needs it."
    )


# U3: any tool call that names the secrets folder is refused. Code that
# reads the folder in its own process (the dashboard, the dispatcher,
# bin/reflect-publish, `reflect secret`) is not a tool call and is not
# affected.
SECRET_DIR_MARKERS: tuple[str, ...] = (
    "agent/secrets",
    ".config/reflection/secrets",
)

# The tool_input fields that name a path, per tool. Grep's `pattern` is
# not one: searching code for the text "agent/secrets" reads no secret.
_PATH_FIELDS: dict[str, tuple[str, ...]] = {
    "Bash": ("command",),
    "Read": ("file_path",),
    "Edit": ("file_path",),
    "MultiEdit": ("file_path",),
    "Write": ("file_path",),
    "NotebookEdit": ("notebook_path",),
    "Grep": ("path", "glob"),
    "Glob": ("pattern", "path"),
}

FOLDER_REFUSAL = (
    "Refused: this tool call names the secrets folder ({marker}). Agents "
    "do not read, list, copy or write files there directly "
    "(internal.never-read-back-secret-values~b4c7b7b8). Use the helper, "
    "which never prints a value:\n"
    "  reflect secret ls                      names, sizes, times\n"
    "  reflect secret check <name>            ok or missing\n"
    "  reflect secret exec VAR=<name> -- cmd  value in cmd's environment, "
    "redacted from its output\n"
    "  ... | reflect secret put <name>        save a generated secret "
    "(mode 600)\n"
    "For shell syntax: reflect secret exec TOKEN=<name> -- sh -c "
    "'curl -H \"Authorization: Bearer $TOKEN\" URL'. If the path is only "
    "text (a commit message, a message body, a search for the string), "
    "leave the path out, use the Grep tool, or send with the MCP tool."
)


def folder_refusal(tool_name: str, tool_input: dict) -> str | None:
    """The refusal for a tool call that names the secrets folder, or None."""
    fields = _PATH_FIELDS.get(tool_name)
    if not fields:
        return None
    for field in fields:
        value = str((tool_input or {}).get(field) or "")
        if not value:
            continue
        forms = [value] if tool_name in ("Bash", "Glob") else _candidates(value)
        for form in forms:
            for marker in SECRET_DIR_MARKERS:
                if marker in form:
                    return FOLDER_REFUSAL.format(marker=marker)
    return None


def refusal(tool_name: str, tool_input: dict, track: str) -> str | None:
    """G1 first (it names the live key rule), then the folder rule."""
    return (g1_read_refusal(tool_name, tool_input, track)
            or folder_refusal(tool_name, tool_input))


def main() -> None:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        track = os.environ.get("REFLECT_TRACK", "")
        msg = refusal(payload.get("tool_name", ""),
                      payload.get("tool_input") or {}, track)
    except Exception:  # noqa: BLE001 — a broken hook must not stop every call
        sys.exit(0)
    if msg:
        print(msg, file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
