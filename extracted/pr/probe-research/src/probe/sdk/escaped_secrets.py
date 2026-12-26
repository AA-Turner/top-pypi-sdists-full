"""the secrets `redaction` hides where an escape is in the way: in the JSON strings inside a text, each at its own place
so that a JSON line still parses, and in encoded text, line by line."""

from __future__ import annotations

import bisect
import functools
import io
import itertools
import re
from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING

from . import redaction

if TYPE_CHECKING:  # pragma: no cover
    from probe.foundation.transcripts.credential_scan.credential_scan import Finding
    from probe.foundation.transcripts.credential_scan.escaped import Level
    from probe.foundation.transcripts.credential_scan.nested import ScrubLoop, ScrubSteps

#: The escape a JSON string goes on with after an address (`...?token=x\\"`, `...\\n`), its quote past the match.
_AFTER_URL = re.compile(r"(?<!\\)\\+(?:[nrt]|\Z)")


def scrub_embedded_url(text: str, *, is_typed: bool = False) -> str:
    """`_scrub_url` for an address in a text, up to the end of the JSON string it is in."""
    after = _AFTER_URL.search(text, text.rfind("&") + 1)  # `?dir=C:\\temp&token=x`: a parameter is still the address
    if after is None:
        return redaction._scrub_url(text, is_typed=is_typed)
    address, rest = text[:after.start()], text[after.start():]
    return redaction._scrub_url(address, is_typed=is_typed) + redaction._scrub_addresses(rest, is_typed=is_typed)


#: The quote that closes a name, and its separator: a bare number after one is a JSON value, so its marker needs the
#: name's quotes.
_QUOTED_NAME = re.compile(r"(?P<quote>[\"']|(?<=\\)u002[27])\s{0,8}:\s{0,8}\Z")


def hide_in_strings(value: str) -> str:
    """`value` with the secrets of the JSON strings inside it hidden, at every depth (`{"cmd": "API_KEY=\\"...\\""}`), and
    the marks around each left as they are, so the line still parses. The strings of a whole JSON document are scrubbed
    one by one instead, unless it writes a character as `\\u00e9` (`merge_hidden`)."""
    from probe.foundation.transcripts.credential_scan.escaped import _count_backslashes

    if "\\" not in value or (redaction._ENCODED_ESCAPE.search(value) is None and redaction._is_json(value)):
        return value
    out: list[str] = []
    cursor = 0
    for found in _find_in_strings(value):
        shown = f"<redacted:{found.rule}>" if found.rule else "<redacted>"
        is_number = value[found.start:found.start + 2].removeprefix("-")[:1].isdigit()
        if is_number and (name := _QUOTED_NAME.search(value, max(0, found.start - 23), found.start)):
            quote = "\\" * _count_backslashes(value, name.start()) + name["quote"]
            shown = quote + shown + quote
        out += value[cursor:found.start], shown
        cursor = found.end
    return "".join([*out, value[cursor:]])


def merge_hidden(value: str, clean: str, before: str) -> str:
    """`value` scrubbed after its strings were (`clean`) and without that (`before`), hiding what either does. Where a
    character is written as `\\u00e9` a credential costs the whole line or string, and what only stood beside one goes
    with it: hiding the strings first must not bring that back, so there `before` is what is hidden further."""
    from probe.foundation.transcripts.credential_scan.decoding import _ENCODED_CHAR

    if before == value:
        return clean
    if redaction._is_json(value):
        return hide_in_strings(before)
    if "<redacted>" in (clean, before) or not value.count("\n") == clean.count("\n") == before.count("\n"):
        return "<redacted>"
    lines = zip(read_lines(value), read_lines(clean), read_lines(before), strict=True)
    return "".join(new if old == line or _ENCODED_CHAR.search(line) is None else hide_in_strings(old)
                   for line, new, old in lines)


def _find_in_strings(value: str) -> list[Finding]:
    """What only the strings inside `value` show. What the scanner finds in `value` as written stays for the passes that
    read it so, unless an escape ends it where no quote began it: they take that for a part of the value."""
    from probe.foundation.transcripts.credential_scan.credential_scan import make_level_reader, scan
    from probe.foundation.transcripts.credential_scan.escaped import find_escaped
    from probe.foundation.transcripts.credential_scan.windows import _dedupe

    read_scan = make_level_reader(should_read_markdown=True)

    def read_level(level: Level) -> Iterator[Finding]:
        yield from read_scan(level)
        yield from read_level_values(level)

    findings = [each for each in find_escaped(value, read_level, more_words=WORDS_IN_STRINGS)
                if redaction.get_hidden_length(value[each.start:each.end]) is None]
    # One that opens with an escape (`\\u0022abc\\u0022\\nls`) is a value whose quote is still escaped at that level: the
    # next one read it exactly. Of two that are the same, the one with a rule's name wins.
    exact = _dedupe(sorted((each for each in findings if value[each.start] != "\\"), key=lambda each: not each.rule))
    findings = _dedupe(exact + [each for each in findings if value[each.start] == "\\" and not _is_around(each, exact)])
    if not findings:
        return []
    seen = [each for each in scan(value, _decode=False, should_read_markdown=False, should_read_escaped=False)
            if value[each.start] != "\\"]
    starts = [found.start for found in seen]

    def find_around(found: Finding) -> int | None:
        """Which of `seen` holds all of `found`."""
        at = bisect.bisect_right(starts, found.start) - 1
        return at if at >= 0 and found.end <= seen[at].end else None

    def is_seen(found: Finding) -> bool:
        if (at := find_around(found)) is None:
            return False
        return value[found.end:found.end + 1] != "\\" or value[seen[at].start - 1:seen[at].start] in ("\"", "'")

    # Once one is hidden here, the pass that would have hidden all around it no longer finds that.
    broken = {find_around(found) for found in findings if not is_seen(found)} - {None}
    hidden = [found for found in findings if not is_seen(found) or find_around(found) in broken]
    return _dedupe(hidden + list(_find_taken_values(value, hidden)))


#: The rest of a pair past its name, up to a value written with any quotes or none. Its own end is looked for this far.
_TAKEN_VALUE = re.compile(
    redaction._ESCAPED_KEY.pattern + r"\\*[\"']?\s*[:=]\s*(?P<open>\\*[\"'])?"
    r"(?P<value>(?(open)[^\r\n]{1,4096}?(?=(?P=open))|[^\s,&;)}\]\"'\\]+))")


def _find_taken_values(value: str, hidden: list[Finding]) -> Iterator[Finding]:
    """The values that lose their name when those of `hidden` go: a bare one runs on into it (`one|api_key="two"`)."""
    from probe.foundation.transcripts.credential_scan.counts import read_pair_count
    from probe.foundation.transcripts.credential_scan.credential_scan import Finding, is_unfilled

    todo, seen = [(found.start, found.end) for found in reversed(hidden)], set()
    while todo:
        first, limit = todo.pop()
        if limit in seen:
            continue  # a chain is read once, not from each of its values
        seen.add(limit)
        for name in redaction._ESCAPED_KEY.finditer(value, max(first, limit - redaction._KEY_REACH), limit):
            pair = _TAKEN_VALUE.match(value, name.start("key")) if redaction.is_sensitive_key(name["key"]) else None
            if pair is None or not pair.end("key") < limit <= pair.start("value") or read_pair_count(pair):
                continue
            start, end = pair.span("value")
            todo.append((start, end))
            is_live = redaction._is_secret_value(pair["key"], pair["value"], is_quoted=pair["open"] is not None)
            if is_live and not is_unfilled(value, start, end):
                yield Finding("", start, end)


def _is_around(outer: Finding, findings: list[Finding]) -> bool:
    """Whether one of ``findings`` (in order, none over another) starts in ``outer``."""
    at = bisect.bisect_left(findings, outer.start, key=lambda each: each.start)
    return at < len(findings) and findings[at].start < outer.end


#: A word of every name and prefix `read_level_values` hides, and how far past one it reads: a value has no longest.
WORDS_IN_STRINGS = dict.fromkeys((
    "token", "secret", "passw", "pwd", "credential", "cookie", "authorization", "sig", "key", "access", "wandb",
    "sk-", "pk-", "rk-", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "ros_", "probe_", "xox", "akia",
), 16_384)


def read_level_values(level: Level) -> Iterator[Finding]:
    """What the passes of `_scrub_prose` hide in one level of a string in a string (the value without its quotes), where
    an escape kept it from them. No rule: it is shown as `<redacted>`."""
    from probe.foundation.transcripts.credential_scan.counts import read_pair_count
    from probe.foundation.transcripts.credential_scan.credential_scan import Finding, is_unfilled
    from probe.foundation.transcripts.credential_scan.values import _has_random_case

    text = level.text
    for header in redaction._AUTH_VALUE.finditer(text):
        if level.has_escape(*header.span()):
            yield Finding("", *header.span(2))
    for token in redaction._TOKEN_PREFIXED.finditer(text):
        if level.has_escape(*token.span()):
            yield Finding("", *token.span())
    for hint in redaction._SENSITIVE_KEY_HINT.finditer(text):
        pair = _match_pair(text, hint.start())
        if pair is None or not redaction.is_sensitive_key(pair["key"]):
            continue
        scheme = _SCHEME.match(text, pair.start("value"))
        if scheme and redaction._credential_shaped(scheme[1]) and (
                any(map(str.isdigit, scheme[1])) or any(map(_has_random_case, _LONG_WORD.findall(scheme[1])))):
            yield Finding("", *scheme.span(1))  # with no escape in it too: the value before it can take its name
        if not level.has_escape(*pair.span()):
            continue
        start, end = pair.span("value")
        value = pair["value"]
        is_quoted = value[:1] in ("'", '"')
        if is_quoted:
            is_closed = len(value) > 1 and value[-1] == value[0]
            start, end = start + 1, end - is_closed
        elif value.lower() in ("bearer", "basic") or value[0] in "{[":
            continue  # the scheme of a header read above; an object, whose own names are read
        elif (quote := _ESCAPED_QUOTE.search(value)) is not None:
            end = start + quote.start()  # a bare value ends at a quote; one level down it is a plain one
        value = text[start:end]
        if not value or read_pair_count(pair) or is_unfilled(text, start, end):
            continue
        if redaction._is_secret_value(pair["key"], value, is_quoted=is_quoted):
            yield Finding("", start, end)


#: The credential after its scheme, under another name than `Authorization` (`token: Bearer x`).
_SCHEME = re.compile(r"(?i:bearer|basic)\s+([^\s,&;)}\]\"'\\]+)")
_LONG_WORD = re.compile(r"[A-Za-z]{10,}")
#: A quote one level down, or deeper. Tried once a run: from each of its places a long one took minutes.
_ESCAPED_QUOTE = re.compile(r"(?<!\\)\\+(?:[\"']|u002[27])")


def _match_pair(text: str, at: int) -> re.Match[str] | None:
    """The `key: value` whose name is around `at`. None for a value a deeper quote opens: that level reads it."""
    start = at
    while start > max(0, at - redaction._KEY_REACH) and (text[start - 1].isalnum() or text[start - 1] in "_.-"):
        start -= 1
    # A quote before it can be its own, or open the text it is in.
    for place in (start - 1, start) if start and text[start - 1] in "\"'" else (start,):
        name = redaction._KEYED_NAME.match(text, place)
        if name and _ESCAPED_QUOTE.match(text, name.end()):
            return None  # before its value is read: that can be the rest of the line
        if name and (pair := redaction._KEYED_VALUE.match(text, place)):
            return pair
    return None


#: A text up to this long is read by its lines even when it is mostly escapes: that costs milliseconds.
_FREE_ESCAPED_CHARS = 10_000


def hide_encoded_lines(value: str, decoded: str, clean: str, make_loop: Callable[[], ScrubLoop]) -> str:
    """`value`, whose escape view `decoded` scrubs to `clean`, with its credentials hidden.

    One readable as written costs its line what it costs in a text with no escapes; one that shows
    only once decoded costs its line, and one that spans lines the whole text. So every line kept is
    one each decoded scan kept too. A changed line with an escape goes whole: the cut may have left a
    piece. No pass adds a newline, so equal counts mean the lines pair up. `make_loop` bounds each
    further reading: a text whose escapes break up a long chain costs far more as written than decoded.
    """
    from probe.foundation.transcripts.credential_scan.decoding import _ENCODED_CHAR, decode_all, decode_layer

    if "\n" not in value or redaction._is_json(value):
        return "<redacted>"
    if len(value) > max(_FREE_ESCAPED_CHARS, 1.5 * len(decoded)):
        return "<redacted>"  # long and mostly escapes: reading it as written costs several times the decoded read
    count = value.count("\n")
    if decoded.count("\n") != count:
        return "<redacted>"
    loops = [make_loop(), make_loop()]
    views = [(decoded, clean)]
    try:
        written = loops[0].run(_scrub_as_written(loops[0], value))
        if clean == "<redacted>":  # an escape in an escape hid it whole: read both levels by their lines
            if redaction._ENCODED_ESCAPE.search(decode_layer(decoded)):
                return "<redacted>"  # encoded three times or more: each level costs one more reading
            loops.append(make_loop())
            views = [(decoded, loops[2].run(_scrub_as_written(loops[2], decoded)))]
        # The key-name passes never decode `\\xNN`, so `clean` can miss `password\\x3d...`.
        fully_decoded = decode_all(decoded)
        if fully_decoded != decoded:
            views.append((fully_decoded, loops[1].run(redaction._scrub_steps(loops[1], fully_decoded, is_whole=True))))
    except ValueError:  # nested too deep, or a lone surrogate in a link only this view holds
        return "<redacted>"
    if any(loop.is_cut for loop in loops) or any(
        text.count("\n") != count for text in (written, *itertools.chain(*views))
    ):
        return "<redacted>"
    kept = io.StringIO()
    pairs = (zip(read_lines(view), read_lines(scrubbed), strict=True) for view, scrubbed in views)
    for line, scrubbed, *seen in zip(read_lines(value), read_lines(written), *pairs, strict=True):
        has_escape = _ENCODED_CHAR.search(line) is not None
        is_hidden = has_escape and scrubbed != line
        for before, after in seen:
            is_hidden = is_hidden or (before != after and (has_escape or scrubbed != after))
        kept.write("<redacted>" + "\n" * line.endswith("\n") if is_hidden else scrubbed)
    return kept.getvalue()


def _scrub_as_written(loop: ScrubLoop, value: str) -> ScrubSteps:
    """The regex passes with nothing decoded, nested values included."""
    clean = yield from redaction._scrub_prose(loop, value, functools.partial(_scrub_as_written, loop), should_decode=False)
    if clean == value:
        loop.remember_unchanged(value)
    return clean


def read_lines(text: str) -> Iterator[str]:
    """Each line with its newline, one at a time: a list of them takes 20 times the text's memory."""
    start = 0
    while (end := text.find("\n", start) + 1):
        yield text[start:end]
        start = end
    yield text[start:]
