"""The secret-check override and its answers on the wire: `X-Probe-Keep-Secrets: <why>` on a write stores that one
request's text exactly as sent; `X-Probe-Kept` and `X-Probe-Redacted` name what was kept or replaced, by place and
rule only, never the value. Both sides format and parse here (plan agent feedback 12-20, FO).

A notice reads `3; /config/c_token=field-name; /body@12=anchored-secret+github-token`: the count of every field, then
up to MAX_NOTICE_FIELDS of them as `path[@line]=rule[+rule]`. A path is a JSON pointer, percent-encoded. One starting
with `…` lost its beginning to the length limit: a label to show, never a pointer to follow.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from urllib.parse import quote, unquote

KEEP_SECRETS_HEADER = "X-Probe-Keep-Secrets"
REDACTED_HEADER = "X-Probe-Redacted"
KEPT_HEADER = "X-Probe-Kept"
#: The server feature that says the header is honoured. Even then, only `X-Probe-Kept` proves a value was kept.
KEEP_SECRETS_FEATURE = "keep_secrets"
#: The rule a keep is recorded under when the scanner itself failed, so nothing could say what the body held.
SCAN_FAILED_RULE = "scan_failed"

MAX_REASON_CHARS = 200
#: Longer than any encoded reason of MAX_REASON_CHARS (4 UTF-8 bytes a character, 3 characters a byte).
_MAX_REASON_WIRE_CHARS = MAX_REASON_CHARS * 12
MAX_NOTICE_FIELDS = 10
MAX_FIELD_CHARS = 120
MAX_NOTICE_CHARS = 2048
_MAX_RULES_CHARS = 48
#: Kept as they are in a path; `;` `=` `@` `+` and every other character are escaped.
_SAFE_PATH_CHARS = "/-._~"
#: Starts a path that lost its beginning.
_CUT_MARK = "…"
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")
_RULE = re.compile(r"[A-Za-z0-9_-]{1,40}")
_FIELD = re.compile(r"(?P<path>[^@=;\s]+)(?:@(?P<line>\d{1,9}))?=(?P<rules>[A-Za-z0-9_+-]+)")


class KeepReasonError(ValueError):
    """The header's reason cannot be used; the message says why and is safe to show."""


@dataclass(frozen=True)
class NoticeField:
    """One field, without its value."""

    path: str
    rules: tuple[str, ...]
    #: The first changed line, from 1, of a text with several; else None.
    line: int | None = None


@dataclass(frozen=True)
class Notice:
    """Every field a write kept or had replaced: how many, and the first of them."""

    count: int
    fields: tuple[NoticeField, ...] = field(default=())


def format_keep_reason(why: str) -> str:
    """The header value for `why`: one line, cut to MAX_REASON_CHARS, percent-encoded. Raises KeepReasonError on
    an empty reason."""
    text = " ".join(_CONTROL.sub(" ", why).split())[:MAX_REASON_CHARS].rstrip()
    if not text:
        raise KeepReasonError(_SAY_WHY)
    return quote(text, safe=" /-._~,:()'", errors="replace")


_SAY_WHY = f"{KEEP_SECRETS_HEADER} needs a reason: say why the values are kept"


def parse_keep_reason(raw: str) -> str:
    """The reason in a header value. Raises KeepReasonError when it is empty, too long, or not one line of text."""
    if len(raw) > _MAX_REASON_WIRE_CHARS:
        raise KeepReasonError(f"{KEEP_SECRETS_HEADER} is over {MAX_REASON_CHARS} characters")
    try:
        text = unquote(raw, errors="strict").strip(" ")
    except UnicodeDecodeError:
        raise KeepReasonError(f"{KEEP_SECRETS_HEADER} is not percent-encoded UTF-8") from None
    if _CONTROL.search(text):
        raise KeepReasonError(f"{KEEP_SECRETS_HEADER} must be one line of text")
    if not text.strip():
        raise KeepReasonError(_SAY_WHY)
    if len(text) > MAX_REASON_CHARS:
        raise KeepReasonError(f"{KEEP_SECRETS_HEADER} is over {MAX_REASON_CHARS} characters")
    return text


def format_field(item: NoticeField, *, max_chars: int = MAX_FIELD_CHARS) -> str:
    """`path[@line]=rule[+rule]`, at most `max_chars`: a long path keeps its end, extra rules are left out."""
    rules = ""
    for rule in item.rules:
        if _RULE.fullmatch(rule) and len(rules) + len(rule) < _MAX_RULES_CHARS:
            rules = f"{rules}+{rule}" if rules else rule
    line = f"@{item.line}" if item.line is not None else ""
    tail = f"{line}={rules or 'unnamed'}"
    return _encode_path(item.path or "/", max_chars - len(tail)) + tail


def _encode_path(path: str, max_chars: int) -> str:
    """`path` percent-encoded within `max_chars`, cut between characters (never inside an escape)."""
    encoded = [quote(char, safe=_SAFE_PATH_CHARS, errors="replace") for char in path[-max_chars:]]
    if len(path) <= max_chars and sum(map(len, encoded)) <= max_chars:
        return "".join(encoded)
    mark = quote(_CUT_MARK)
    room = max_chars - len(mark)
    kept: list[str] = []
    for piece in reversed(encoded):
        if len(piece) > room:
            break
        room -= len(piece)
        kept.append(piece)
    return mark + "".join(reversed(kept))


def format_notice(count: int, fields: Iterable[NoticeField]) -> str:
    """The value of `X-Probe-Kept` / `X-Probe-Redacted`, ASCII and at most MAX_NOTICE_CHARS."""
    parts = [str(count)]
    for item in list(fields)[:MAX_NOTICE_FIELDS]:
        part = format_field(item)
        if sum(len(p) + 2 for p in parts) + len(part) > MAX_NOTICE_CHARS:
            break
        parts.append(part)
    return "; ".join(parts)


def parse_notice(raw: str | None) -> Notice | None:
    """A notice header's value; None when there is none or its count is unreadable. A field it cannot read is left
    out: a newer server's extra words never break a client."""
    if not raw:
        return None
    head, *parts = [part.strip() for part in raw[:MAX_NOTICE_CHARS].split(";")]
    if not re.fullmatch(r"\d{1,12}", head):
        return None
    fields = []
    for part in parts:
        match = _FIELD.fullmatch(part)
        if match is not None:
            line = match["line"]
            rules = tuple(rule for rule in match["rules"].split("+") if rule)
            fields.append(NoticeField(unquote(match["path"]), rules, int(line) if line else None))
    return Notice(count=int(head), fields=tuple(fields))
