"""How the CLI says a write did not reach Probe (lineage plan L14).

Stdlib only and tiny, like `key_refusal`: the CLI prints these lines and the
daemon's tools read them; neither imports the other (the CLI module takes ~0.6s to load).

A write that failed but could succeed later (no answer, a 5xx, a credential
refused for now) waits in the outbox: exit 0, stderr line with `QUEUED_PREFIX`;
the daemon's logbook records it as `queued`, never recorded. If the outbox
cannot keep it either: `NOT_QUEUED_PREFIX`, exit 1. A 4xx refusal is neither:
it raises and the CLI exits 1 with the server's message.
"""

from __future__ import annotations

import re

#: Starts the stderr line of a write that is waiting in the outbox.
QUEUED_PREFIX = "probe: queued: "
#: Starts the stderr line of a write that reached neither Probe nor the outbox.
NOT_QUEUED_PREFIX = "probe: NOT queued: "

_QUEUED_LINE = re.compile(r"^" + re.escape(QUEUED_PREFIX), re.MULTILINE)
#: What every `set_aside_line` says after its error, on a `NOT_QUEUED_PREFIX` line.
_SET_ASIDE_WORDS = "; kept in the outbox, not resent: "
_SET_ASIDE_LINE = re.compile(r"^" + re.escape(NOT_QUEUED_PREFIX) + r"[^\n]*" + re.escape(_SET_ASIDE_WORDS),
                             re.MULTILINE)


#: Said under a Probe daemon when Probe refused a write's `Idempotency-Key` as already used for another request
#: (`idempotency_key_reused`), followed by that key: the daemon reads it as an earlier run of the same command having
#: landed (`process._settle_recorded_earlier`).
KEY_REUSED_PREFIX = "probe: key reused: "


def queued_line(method: str, path: str, error: str, *, is_possibly_landed: bool = False,
                is_resend_single: bool = False) -> str:
    """``is_possibly_landed``: the send may have been stored (a 5xx, a lost reply), so the line never says
    it was not delivered; its resend goes under the same key. ``is_resend_single``: the client knows Probe
    replays that key (or the route is safe to send twice), so it can say the write is recorded once;
    otherwise the drain checks first and keeps the write for a person when Probe does not keep the key."""
    error = _to_one_line(error)
    if is_possibly_landed and is_resend_single:
        return (f"{QUEUED_PREFIX}{method} {path}: {error}, so Probe may already have it; it waits in the "
                "outbox and is resent under the same key, so it is recorded once - see `probe outbox status`")
    if is_possibly_landed:
        return (f"{QUEUED_PREFIX}{method} {path}: {error}, so Probe may already have it; it waits in the "
                "outbox and is resent under the same key once Probe confirms it keeps that key (else it is "
                "kept for you to check) - see `probe outbox status`")
    return (f"{QUEUED_PREFIX}{method} {path} was not delivered ({error}); it waits in the outbox and "
            "is sent once Probe answers - see `probe outbox status`")


def set_aside_line(method: str, path: str, error: str, op_id: str) -> str:
    """A write that may have landed and that no key keeps single if sent again: kept in the outbox, never
    resent by itself. Not a queued line (the daemon must not file it `queued`), and never "run it again"."""
    error = _to_one_line(error)
    return (f"{NOT_QUEUED_PREFIX}{method} {path} may already be in Probe ({error}){_SET_ASIDE_WORDS}check "
            f"whether it is there before running this again; `probe outbox retry {op_id}` sends it")


def not_queued_line(method: str, path: str, error: str, *, is_possibly_landed: bool = False) -> str:
    """A write neither Probe nor the outbox took. ``is_possibly_landed``: its send may have been stored (a 5xx,
    a lost reply), so the line never says nothing was written."""
    error = _to_one_line(error)
    if is_possibly_landed:
        return (f"{NOT_QUEUED_PREFIX}{method} {path} may already be in Probe ({error}) and the outbox could not "
                "keep it: check whether it is there before running this again")
    return (f"{NOT_QUEUED_PREFIX}{method} {path} was not delivered ({error}) and the outbox could not "
            "keep it - nothing was written; run the command again")


def _to_one_line(error: str) -> str:
    """``error`` on one line: a proxy's HTML page (CR/LF) or a JSON detail with newlines would split a line the
    daemon reads line by line (`was_queued`, `was_set_aside`)."""
    return " ".join(str(error).split())


def was_set_aside(stderr: str | None) -> bool:
    """Whether stderr has a set-aside line (`set_aside_line`): a write kept in failed/, never queued. Stderr only."""
    return bool(_SET_ASIDE_LINE.search(stderr or ""))


def was_queued(stderr: str | None) -> bool:
    """Whether stderr has a queued line. Pass stderr only: stdout can quote anything."""
    return bool(_QUEUED_LINE.search(stderr or ""))
