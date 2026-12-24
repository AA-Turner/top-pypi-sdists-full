"""A note's text as typed and as Probe stores it, when some of it looks like a key.

A note goes as typed (`to_sent_note` has the one exception). The server hides what looks like a key in what this save
adds, and leaves what the stored note already holds; so the stored text is read back, never worked out here."""

from __future__ import annotations

from collections.abc import Callable
from itertools import groupby
from typing import Any

from ....keep_secrets import can_server_keep, get_keep_reason, note_hidden

#: A whole text a rule gave up on.
_WIPED = "<redacted>"


def get_stored_form(field: str, text: str) -> str:
    """`text` with all that looks like a key hidden, as a server stores a new text under `field`. Applied until it stops
    changing, because it runs more than once on the way."""
    from ....redaction import default_scrub

    for _ in range(3):
        scrubbed = default_scrub({field: text})[field]
        if scrubbed == text:
            break
        text = scrubbed
    return text


def to_sent_note(client: Any, text: str) -> str:
    """``text`` as a save sends it: as typed. Only an older server, where a key written with escapes (`sk%2D...`) turns
    the WHOLE note into `<redacted>`, gets what looks like a key hidden here, so the note keeps its other lines."""
    from probe.foundation.transcripts.credential_scan.decoding import _ENCODED_CHAR

    if _ENCODED_CHAR.search(text) is None:
        return text
    hidden = get_stored_form("notes", text)
    if hidden == text or can_server_keep(client) is not False:
        return text
    if hidden != _WIPED:
        return hidden
    # Something over several lines (a private key) beside an escape: each read apart, then no line with an escape.
    apart = _hide_apart(text, lambda line: get_stored_form("notes", line))
    return apart if get_stored_form("notes", apart) != _WIPED else _hide_apart(text, lambda _line: _WIPED)


def _hide_apart(text: str, hide_escaped: Callable[[str], str]) -> str:
    """``text`` with each line that holds an escape hidden by ``hide_escaped``, and the lines between read as blocks."""
    from probe.foundation.transcripts.credential_scan.decoding import _ENCODED_CHAR

    out: list[str] = []
    for has_escape, lines in groupby(text.split("\n"), key=lambda line: _ENCODED_CHAR.search(line) is not None):
        out += [hide_escaped(line) for line in lines] if has_escape else [get_stored_form("notes", "\n".join(lines))]
    return "\n".join(out)


def is_same_note(document: str, sent: str, *, client: Any = None) -> bool:
    """Whether the note's text ``document`` is what a save of ``sent`` stores, whichever of its keys were hidden. With
    ``client``: a save that asks this server to keep its text is stored only as it was sent."""
    if document == sent:
        return True
    if client is not None and get_keep_reason() is not None and can_server_keep(client) is not False:
        return False
    return get_stored_form("notes", document) == get_stored_form("notes", sent)


def load_saved_text(read: Callable[[], tuple[str, Any]], sent: str, version: Any) -> str | None:
    """What a landed save of ``sent`` stored as ``version``: read back (``read``: the note's text and version now) when
    some of it looks like a key. None when that text cannot be read any more."""
    if get_stored_form("notes", sent) == sent:
        return sent
    try:
        document, now = read()
    except Exception:  # noqa: BLE001 -- the save landed; only this machine's copy waits for the next read
        return None
    return document if now == version else None


def say_hidden_line(client: Any, place: str, sent: str, stored: str | None) -> None:
    """A server from before `X-Probe-Redacted` says nothing of what it hid: the first line it changed, told from here.
    ``stored`` None: not read back, so worked out from ``sent``."""
    if stored is None:
        stored = get_stored_form("notes", sent)
    if stored == sent or can_server_keep(client):
        return
    lines = zip(sent.split("\n"), stored.split("\n"))
    line = next((number for number, (mine, theirs) in enumerate(lines, 1) if mine != theirs), None)
    note_hidden(place, line=line, transport=getattr(client, "transport", None))
