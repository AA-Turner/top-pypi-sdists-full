"""Mandatory scrubbing for captured SDK data and outbound JSON payloads.

Field names provide context for opaque credentials; the shared tap scanner
recognizes credentials in free text. Neither auth headers nor SDK Settings
pass through this module. Failures propagate so callers cannot send raw data.
"""

from __future__ import annotations

import bisect
import functools
import itertools
import json
import re
from collections.abc import Callable, Iterable, Iterator
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

if TYPE_CHECKING:  # pragma: no cover
    from probe.foundation.transcripts.credential_scan.credential_scan import Finding
    from probe.foundation.transcripts.credential_scan.nested import ScrubLoop, ScrubSteps

_CREDENTIAL_URI = re.compile(r"(?<![A-Za-z0-9+.-])(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*://)[^/@\s]+@")
_SENSITIVE_KEYS = {
    "api_key",
    "apikey",
    "aws_access_key_id",
    "authorization",
    "auth_token",
    "access_token",
    "bearer_token",
    "cookie",
    "credential",
    "credentials",
    "id_token",
    "password",
    "passwd",
    "pwd",
    "set_cookie",
    "private_key",
    "refresh_token",
    "secret",
    "token",
    "wandb_key",
}
#: Tokenizer vocabulary entries and token positions, not credentials -- "_token"
#: suffixes that must SURVIVE scrubbing (an eos_token in a training config is
#: data; a sample's `generated_by` piece spans `first_token`..`last_token`).
_MODEL_TOKEN_KEYS = {
    "bos_token", "cls_token", "eos_token", "first_token", "last_token", "mask_token", "pad_token", "sep_token",
    "stop_token", "unk_token",
}  # fmt: skip
#: Sensitive names that are ALSO ordinary English words: `cookie` is a biscuit too, and a GSM8K answer reading
#: `60 cookies * $0.10/cookie = $<<60*0.1=6>>6.` cost a 500-row file its upload. Under these alone the VALUE must look
#: like key material too, in free text and under a dictionary key; a compound (`auth_token`) and a URL parameter
#: (`?token=`, machine syntax) go by the name. `password` and `authorization` are left out: rarely nouns before `=`,
#: and missing one costs more than the noise.
_PLAIN_WORD_KEYS = {"cookie", "credential", "credentials", "secret", "token"}
#: A custom redactor's marker is EVIDENCE the field held a credential, so a
#: plain-word key canonicalizes it even though a marker is not key-shaped.
#: `<redacted>` itself is already handled as an indirect value.
_REDACTION_MARKER = re.compile(r"(?i)^[<\[{(]\s*redacted\b[^>\]})]*[>\]})]$")


def _normalize_key(key: str) -> str:
    """`setCookie`, `SET-COOKIE` and `set_cookie` are one name."""
    separated = re.sub(r"(?<=[A-Z])([A-Z][a-z])", r"_\1", key)  # never `[A-Z]+` first: it took a long name squared
    separated = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", separated)
    return re.sub(r"[^a-z0-9]+", "_", separated.lower()).strip("_")


def _plain_word_key(key: str) -> bool:
    """Sensitive ONLY because the whole name is an ordinary English word."""
    return _normalize_key(key) in _PLAIN_WORD_KEYS


# ---------------------------------------------------------------------------
# The scrub cache (plan items (k) and 1.3)
# ---------------------------------------------------------------------------
# `scrub_string` and `is_sensitive_key` are pure, and the SDK asks them the same questions over and over (each op is
# scrubbed more than once, and keys, hosts and timestamps repeat in every row): a 10k-row read list took ~3.9 s. A
# bounded LRU makes a repeat a dict lookup.
#
# Only strings up to SCRUB_CACHE_MAX_CHARS are cached: the short ones repeat, and it bounds the memory (a few MB).
# SCRUB_CACHE_SIZE holds a whole read list (inputs.MAX_PATHS = 10k paths) plus the keys: a smaller LRU evicts every
# entry before its second use. A read row's distinct-per-row fields never get here (`stamp_scrub` lifts them).
#
# OFF UNLESS A RESEARCHER'S RUN TURNS IT ON (`enable_scrub_cache`, by `Client.run` and `probe.init`): a process that
# serves many tenants would hold raw credentials for its lifetime, and a hit's speed would tell one tenant what another
# sent. `forbid_scrub_cache` keeps it off for good there, and the vendored copies can never enable it. It is the one
# scrubber cache, not a per-caller one (plan item 1.3 reuses it).
_CACHE_ENABLED = False
_CACHE_FORBIDDEN = False
SCRUB_CACHE_MAX_CHARS = 256
SCRUB_CACHE_SIZE = 16_384


def enable_scrub_cache() -> bool:
    """Turn the scrub cache on for this process; returns whether it is on. Called where a researcher's process opens a
    run (`Client.run`, `probe.init`). A no-op in a vendored copy and after `forbid_scrub_cache`."""
    global _CACHE_ENABLED
    if not _CACHE_FORBIDDEN and __name__.startswith("probe."):
        _CACHE_ENABLED = True
    return _CACHE_ENABLED


def forbid_scrub_cache() -> None:
    """Keep the scrub cache off in this process for good, and empty it: for one serving many tenants (hosted MCP)."""
    global _CACHE_ENABLED, _CACHE_FORBIDDEN
    _CACHE_FORBIDDEN = True
    _CACHE_ENABLED = False
    clear_caches()


def clear_caches() -> None:
    """Forget every cached scrub: for tests that swap a scanner rule out."""
    _scrub_string_cached.cache_clear()
    _is_sensitive_key_cached.cache_clear()


def is_sensitive_key(key: str) -> bool:
    """Whether a field NAME marks its value as a credential. Cached (see above)."""
    if _CACHE_ENABLED and isinstance(key, str) and len(key) <= SCRUB_CACHE_MAX_CHARS:
        return _is_sensitive_key_cached(key)
    return _is_sensitive_key(key)


def _make_name_check() -> Callable[[str], bool]:
    """`is_sensitive_key` for one scrub or pass over a text: each name is judged once, and forgotten with it."""
    return functools.lru_cache(maxsize=65_536)(is_sensitive_key)


def _is_sensitive_key(key: str) -> bool:
    # Generated dictionary-key placeholders are labels, not credential fields.
    # Re-scrubbing them must not erase their already-scrubbed sibling values.
    if re.fullmatch(r"<redacted(?::[a-z0-9-]+)?>(?::[0-9]+)?", key):
        return False
    normalized = _normalize_key(key)
    parts = set(normalized.split("_"))
    token_secret = normalized.endswith("_token") and normalized not in _MODEL_TOKEN_KEYS
    signed_secret = normalized.endswith(("_signature", "_sig"))
    # `<vendor>_api_key` is a credential in every case we have met, and the value alone cannot tell you: a wandb key is
    # 40 lowercase hex characters, the same shape as content hashes that must be preserved. The KEY NAME is the only
    # signal, so it has to be enough. Deliberately `_api_key` and not `_key`: `sort_key`, `primary_key` and `group_key`
    # are ordinary config fields and eating them would make the scrubber something people turn off.
    vendor_api_key = normalized.endswith("_api_key")
    return (
        normalized in _SENSITIVE_KEYS
        or token_secret
        or signed_secret
        or vendor_api_key
        or bool(parts & {"password", "secret", "credential", "credentials"})
    )


#: URL-shaped spans INSIDE a larger string: `TransportError("GET https://h/x?token=S: boom")` has no scheme at
#: position 0, so parsing the whole value as a URL left its token.
_URL_START = re.compile(r"(?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]*://(?=[^\s'\"<>])")
_EMBEDDED_URL = re.compile(_URL_START.pattern + r"[^\s'\"<>]+")


def _scrub_url(url: str, *, is_typed: bool = False) -> str:
    """The address with its credentials hidden. `is_typed`: a note's `&amp;x\\_y=1` keeps its spelling."""
    try:
        parsed = urlsplit(url)
    except ValueError:
        return _CREDENTIAL_URI.sub(r"\g<scheme><redacted>@", url)
    if not parsed.scheme or not parsed.netloc:
        return url
    # Parse before introducing '<redacted>': angle brackets terminate the URL
    # matcher, and replacing userinfo first used to hide its entire query.
    netloc = parsed.netloc
    if "@" in netloc:
        netloc = "<redacted>@" + netloc.rsplit("@", 1)[1]
    from probe.foundation.transcripts.credential_scan import is_count

    def parameters(value: str) -> str:
        value = value.replace("%3Credacted%3E", "<redacted>")
        pairs = parse_qsl(value, keep_blank_values=True)
        hidden = [is_sensitive_key(k) and not is_count(k, v) for k, v in pairs]
        if not any(is_hidden and v not in ("", "<redacted>") for is_hidden, (_, v) in zip(hidden, pairs, strict=True)):
            return value
        shown = [(k, "<redacted>" if is_hidden else v) for is_hidden, (k, v) in zip(hidden, pairs, strict=True)]
        return urlencode(shown, safe="\\;*[]" if is_typed else "").replace("%3Credacted%3E", "<redacted>")
    query, fragment = parameters(parsed.query), parameters(parsed.fragment)
    if netloc == parsed.netloc and query == parsed.query and fragment == parsed.fragment:
        return url  # No credential changed; retain scheme case and URL spelling.
    return urlunsplit((parsed.scheme, netloc, parsed.path, query, fragment))


def scrub_string(value: str, *, _depth: int = 0) -> str:
    """Scrub secrets in prose without removing ordinary paths or identifiers.

    Cached for strings up to SCRUB_CACHE_MAX_CHARS (see "The scrub cache"): the
    answer is a pure function of the string, so a repeat is a dict lookup."""
    if _depth == 0 and _CACHE_ENABLED and isinstance(value, str) and len(value) <= SCRUB_CACHE_MAX_CHARS:
        return _scrub_string_cached(value)
    return _scrub_string(value, _depth=_depth)


def _scrub_string(value: str, *, _depth: int = 0) -> str:
    """`scrub_string` without the cache."""
    from probe.foundation.transcripts.credential_scan.nested import ScrubLoop
    from probe.sdk.escaped_secrets import hide_in_strings, merge_hidden

    is_sensitive = _make_name_check()

    def scrub(text: str, *, is_nested: bool = False) -> str:
        loop = ScrubLoop(is_sensitive=is_sensitive, can_skip=_ENCODED_ESCAPE.search(text) is None)
        steps = _scrub_steps(loop, text, depth=_depth, is_whole=_depth > 0, is_nested=is_nested)
        return _hide_escaped(text, loop.run(steps))

    shown = hide_in_strings(value)
    clean = scrub(shown)
    if shown != value and _ENCODED_ESCAPE.search(value):
        return merge_hidden(value, clean, scrub(value, is_nested=True))
    return clean


def _scrub_steps(
    loop: ScrubLoop, value: str, *, depth: int = 0, is_whole: bool = False, is_nested: bool = False
) -> ScrubSteps:
    """`scrub_string`, step by step. `is_whole`: an encoded credential hides the text, never its lines alone.
    `is_nested`: its strings were read already, in the whole text."""
    # Inspect the original credential before ordinary scrubbing can remove
    # its prefix and leave a NUL-separated suffix behind. The inspection view
    # is never returned. Recursive JSON/encoded-text inspection uses this too.
    if "\x00" in value:
        view = value.replace("\x00", "")
        if (yield _scrub_steps(loop, view, depth=depth, is_whole=True)) != view:
            return "<redacted>"

    if _ENCODED_ESCAPE.search(value):
        if depth >= 4:
            raise ValueError("encoded content exceeds scrubber nesting limit")
        from probe.foundation.transcripts.credential_scan.decoding import decode_layer
        from probe.foundation.transcripts.credential_scan.nested import ScrubLoop
        from probe.sdk.escaped_secrets import hide_encoded_lines, hide_in_strings

        view = decode_layer(value)
        decoded = view if is_nested else hide_in_strings(view)
        already_read = loop.read
        clean = yield _scrub_steps(loop, decoded, depth=depth + 1, is_whole=True)
        if clean != view:
            # A changed decoded view proves the text holds a credential. Benign encoded text goes on.
            if is_whole:
                return "<redacted>"
            limit = 3 * len(value) + 2 * (loop.read - already_read)
            return hide_encoded_lines(value, view, clean, functools.partial(
                ScrubLoop, free_levels=0, limit=limit, unchanged=loop.unchanged, is_sensitive=loop.is_sensitive))

    # Parse embedded serialized objects so key context survives JSON escaping.
    if value.lstrip().startswith(("{", "[")):
        try:
            decoded = json.loads(value)
        except (ValueError, TypeError):
            pass
        else:
            clean = default_scrub(decoded)
            if clean != decoded:
                return json.dumps(clean, ensure_ascii=False)
            return value  # Every semantic leaf was inspected; retain formatting.
    clean = yield from _scrub_prose(loop, value, functools.partial(_scrub_steps, loop, is_whole=is_whole, is_nested=True))
    if is_whole and clean == value:
        loop.remember_unchanged(value)
    return clean


def _scrub_addresses(value: str, *, is_typed: bool = False, known: dict[tuple[bool, str], str] | None = None) -> str:
    """The first passes: the credentials in addresses and `Authorization` headers. `known`: `scrub_embedded_url`."""
    scanner = _get_scanner()
    starts = scanner.starts
    value = starts.replace_matches(
        value, starts.find_addresses(_EMBEDDED_URL, value),
        lambda m: scanner.scrub_embedded_url(m.group(0), is_typed=is_typed, known=known))
    return starts.replace_matches(value, starts.find_led(_AUTH_VALUE, value), lambda m: m.group(1) + "<redacted>")


@functools.lru_cache(maxsize=1)
def _get_scanner() -> SimpleNamespace:
    """What the regex passes call of the scanner, imported at the first text: a long one holds 200,000 values, each a
    text of its own, and an `import` statement takes a microsecond."""
    from probe.foundation.transcripts.credential_scan import counts, credential_scan, events, nested, starts
    from probe.sdk.escaped_secrets import scrub_embedded_url

    return SimpleNamespace(
        counts=counts, credential_scan=credential_scan, events=events, nested=nested, starts=starts,
        scrub_embedded_url=scrub_embedded_url)


def _scrub_prose(
    loop: ScrubLoop, value: str, scrub_nested: Callable[[str], ScrubSteps], *, should_decode: bool = True
) -> ScrubSteps:
    """The regex passes over one text. `scrub_nested` scrubs the value of an ordinary `key: value`."""
    scanner = _get_scanner()
    starts = scanner.starts
    scrubbed = _scrub_addresses(value, known=loop.addresses)
    scrubbed, _ = scanner.events._replaced(scrubbed, scanner.credential_scan.scan(
        scrubbed, _decode=should_decode, should_read_markdown=False, should_read_escaped=False))
    is_sensitive_name = loop.is_sensitive or is_sensitive_key
    out: list[str] = []
    cursor = at = 0
    # A search, not `finditer`: a waiting iterator keeps ~200 bytes per character it matched, at every link.
    while (name := starts.search_name(_KEYED_NAME, scrubbed, max(at, cursor))) is not None:
        is_sensitive = is_sensitive_name(name["key"])
        if is_sensitive and (count := scanner.counts.read_pair_count(name)):
            at = name.end() + count  # before its value is read: that can be the rest of the line
            continue
        if is_sensitive and (hidden_end := _find_marker_end(scrubbed, name.end())):
            at = hidden_end  # as above: what follows is read here, not in a call for each marker
            continue
        # A name that is no secret's needs only where its value ends, not its key read again.
        match = _KEYED_VALUE.match(scrubbed, name.start()) if is_sensitive else _VALUE.match(scrubbed, name.end())
        if match is None:
            at = name.start() + 1
            continue
        if is_sensitive:
            out += scrubbed[cursor:match.start()], _keyed(match)
        else:
            start = scanner.nested.find_nested_start(scrubbed, *match.span("value")) if loop.can_skip else match.start("value")
            nested = scrubbed[start:match.end()]
            out.append(scrubbed[cursor:start])
            if not nested or nested in loop.unchanged:
                out.append(nested)
            else:
                out.append((yield scrub_nested(nested)) if loop.can_read(nested) else "<redacted>")
        cursor = match.end()
    out.append(scrubbed[cursor:])
    # Vendor prefixes, short synthetic credentials included. Never a global entropy sweep: UUIDs and model words are
    # content, not evidence of a secret.
    scrubbed = "".join(out)
    return starts.replace_matches(scrubbed, starts.find_led(_TOKEN_PREFIXED, scrubbed), lambda _: "<redacted>")


#: A key found in the text as sent is looked for in the scrubbed one, through this many characters in all. One that could
#: be a name used elsewhere (`asyncpg.Connection`) is looked for with this much of what is before it.
_SEEN_BEFORE, _SEEN_SEARCH_CHARS = 24, 500_000_000
#: As far as a text is read through its Markdown escapes: a third of what reading its chains may take (`ScrubLoop`).
_ESCAPED_LIMIT = 8_000_000


def _hide_escaped(value: str, clean: str) -> str:
    """`clean`, what reading `value` as written left, without the keys only its Markdown escapes hid from that.

    A pass of its own over the finished answer: it hides more, never less, and cuts nothing where it stops. It reads the
    text a fixed number of times and no value in a value, so a chain costs what any text of its length does.
    """
    from probe.foundation.transcripts.credential_scan.decoding import (
        _MARKDOWN_ESCAPE,
        decode_layer,
        find_typed,
        hide_rests,
    )
    from probe.foundation.transcripts.credential_scan.values import is_token_shaped
    from probe.sdk.escaped_secrets import find_changed_lines, replace_lines, write_typed_addresses

    is_typed, is_encoded = (escape.search(value) is not None for escape in (_MARKDOWN_ESCAPE, _ENCODED_ESCAPE))
    if clean == "<redacted>" or not (is_typed or is_encoded) or _is_json(value):
        return clean  # of a JSON document each string was read alone
    if "\x00" in value:
        view = value.replace("\x00", "")
        return clean if _hide_escaped(view, view) == view else "<redacted>"
    text = clean[:_ESCAPED_LIMIT]
    if is_typed:
        source = _scrub_addresses(value[:_ESCAPED_LIMIT], is_typed=True)
        text = write_typed_addresses(value[:_ESCAPED_LIMIT], text)
        # Where more was hidden, a rule may no longer find what it finds in `source`.
        keys = find_typed(source) if text != source else []
        if text != source:
            text = hide_rests(source, text, _find_rests(source, keys))
        text = _hide_typed(text)
        for key in keys[:_SEEN_SEARCH_CHARS // (len(text) + 1)]:
            found = source[key.start:key.end]
            is_random = any(map(str.isdigit, found)) and is_token_shaped(found)
            before = "" if is_random else source[max(0, key.start - _SEEN_BEFORE):key.start]
            text = text.replace(before + found, f"{before}<redacted:{key.rule}>")
    if is_encoded and _MARKDOWN_ESCAPE.search(decoded := decode_layer(text)):
        typed = _hide_typed(decoded)
        if typed != decoded:  # as in `hide_encoded_lines`: such a key costs its line
            if not (count := text.count("\n")) == decoded.count("\n") == typed.count("\n"):
                return "<redacted>"
            hidden = find_changed_lines(decoded, typed)
            text = replace_lines(text, ((number, "<redacted>" + "\n" * (number < count)) for number in hidden))
    return text + clean[_ESCAPED_LIMIT:]


def _hide_typed(text: str) -> str:
    """``text`` with each key it holds behind Markdown escapes hidden in place."""
    from probe.foundation.transcripts.credential_scan.decoding import find_typed
    from probe.foundation.transcripts.credential_scan.events import _replaced
    from probe.foundation.transcripts.credential_scan.starts import find_led, replace_matches
    from probe.sdk.escaped_secrets import find_secret_names

    clean, _ = _replaced(text, find_typed(text))
    clean = replace_matches(clean, find_led(_ESCAPED_TOKEN_PREFIXED, clean), lambda _: "<redacted>")
    out: list[str] = []
    cursor = 0
    for start, end, shown in _find_escaped_values(clean, find_secret_names(clean)):
        out += clean[cursor:start], shown
        cursor = end
    return "".join([*out, clean[cursor:]])


def _find_rests(value: str, keys: list[Finding]) -> Iterator[tuple[int, int]]:
    """What can be left of a hidden key: as written it ends at its first escape (`<redacted>\\_rest`), and a value takes
    the next secret's name and leaves that one's value (`<redacted>"key"`)."""
    from probe.foundation.transcripts.credential_scan.counts import read_pair_count
    from probe.foundation.transcripts.credential_scan.decoding import _MARKDOWN_ESCAPE
    from probe.sdk.escaped_secrets import find_secret_names

    tokens = (token.span() for token in _ESCAPED_TOKEN_PREFIXED.finditer(value))
    for start, end in itertools.chain(((key.start, key.end) for key in keys), tokens):
        for escape in _MARKDOWN_ESCAPE.finditer(value, start, end):
            yield escape.start(), end
            if escape[0][0] == "&":
                yield escape.end() - 1, end  # `&amp` was read as the key's own, up to its `;`
    cursor = 0
    is_sensitive = _make_name_check()
    for key in find_secret_names(value):
        if key.start() < cursor or not is_sensitive(key["key"]):
            continue
        name = _ESCAPED_NAME.match(value, key.start())
        if name is None or read_pair_count(name) or not (pair := _ESCAPED_KEYED_VALUE.match(value, key.start())):
            continue
        cursor = pair.end()
        end = _find_hidden_end(value, *pair.span("value"))
        if end > cursor and _MARKDOWN_ESCAPE.search(value, pair.start(), end):
            yield cursor, end
            cursor = end


def _find_escaped_values(text: str, names: Iterable[re.Match[str]]) -> Iterator[tuple[int, int, str]]:
    """What to hide that only a name or its value read through Markdown shows: where, and what is shown there. A pair
    with no escape was read before, as in a text without one: here only when a marker beside its name hid it from that."""
    from probe.foundation.transcripts.credential_scan.counts import read_pair_count
    from probe.foundation.transcripts.credential_scan.decoding import _MARKDOWN_ESCAPE

    cursor = 0
    is_sensitive = _make_name_check()
    for key in names:
        if key["q"] and (key.start() < cursor or not _ESCAPED_NAME.match(text, key.start())):
            key = _ESCAPED_KEY.match(text, key.start("key")) or key  # the quote before it was the last value's
        start = key.start()
        if start < cursor or not is_sensitive(key["key"]):
            continue
        is_name_new = "\\" in key["key"] or _AFTER_MARKER.search(text, max(0, start - _MARKER_REACH), start)
        if is_name_new or _plain_word_key(key["key"]):
            name = _ESCAPED_NAME.match(text, start)
            if name is not None and read_pair_count(name):
                continue
            if name is not None and (hidden_end := _find_marker_end(text, name.end())):
                cursor = hidden_end
                continue
            reach = len(text) if is_name_new else start + _PLAIN_WORD_REACH
            pair = _ESCAPED_KEYED_VALUE.match(text, start, reach)
            if pair and (is_name_new or (pair.end() < reach and _MARKDOWN_ESCAPE.search(pair["value"]))):
                shown = _keyed(pair, is_typed=True)
                if shown != pair[0]:
                    cursor = _find_hidden_end(text, *pair.span("value"))
                    yield start, cursor, shown
                    continue
                if is_name_new:
                    cursor = pair.end()
                    continue
        if (pair := _BRACKETED_PAIR.match(text, start)) and _credential_shaped(pair["value"]):
            cursor = pair.end("value")
            yield pair.start("value"), cursor, "<redacted>"


def _find_hidden_end(text: str, start: int, end: int) -> int:
    """The end of a hidden value, with the next secret's value when it took that one's name (`one|api_key="two"`)."""
    for key in _ESCAPED_KEY.finditer(text, max(start, end - _KEY_REACH)):
        if key.start() >= end:
            break
        if is_sensitive_key(key["key"]) and (pair := _ESCAPED_KEYED_VALUE.match(text, key.start())):
            end = max(end, pair.end())
    return end


def _is_json(value: str) -> bool:
    """Whether the text is one JSON document: its keys reach values on other lines."""
    if not value.lstrip().startswith(("{", "[")):
        return False
    try:
        json.loads(value)
    except RecursionError:
        return True  # too deep to say: the caller hides it
    except ValueError:
        return False
    return True


_scrub_string_cached = functools.lru_cache(maxsize=SCRUB_CACHE_SIZE)(lambda value: _scrub_string(value))
_is_sensitive_key_cached = functools.lru_cache(maxsize=SCRUB_CACHE_SIZE)(lambda key: _is_sensitive_key(key))


def default_scrub(value: Any, *, key: str = "") -> Any:
    """Scrub credential keys and contents recursively, including opaque reprs."""
    # Typed flags are not credentials, even under names such as
    # `synthetic_credentials_absent`. Strings and numbers still use key context.
    if value is None or isinstance(value, bool):
        return value
    name = key.replace("\x00", "")
    sensitive = is_sensitive_key(name)
    if (
        sensitive
        and _plain_word_key(name)
        # A CONTAINER under a credential name is a credential bundle, dropped whole: `{"credentials": {...}}`
        # can hide a key under an inner name no rule recognizes.
        and isinstance(value, (str, int, float))
        and not (
            isinstance(value, str)
            and (_credential_shaped(value) or _REDACTION_MARKER.match(value))
        )
    ):
        # An ordinary English word names a credential FIELD only when its value is key-shaped too:
        # `{"token": "\u0120the", "id": 262}` is a tokenizer's vocabulary row, `{"token": "ghp_..."}`
        # still redacts. The value goes on to the content rules below.
        sensitive = False
    if sensitive and isinstance(value, (int, float)):
        from probe.foundation.transcripts.credential_scan import is_count

        sensitive = not is_count(name, value)
    if sensitive:
        return value if isinstance(value, str) and _indirect_value(value) else "<redacted>"
    if isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return scrub_string(value)
    if isinstance(value, dict):
        result = {}
        reserved = {str(item_key) for item_key in value}
        for item_key, item in value.items():
            original = str(item_key)
            clean_key = scrub_string(original)
            candidate = clean_key
            suffix = 1
            while candidate in result or (clean_key != original and candidate in reserved):
                candidate = f"{clean_key}:{suffix}"
                suffix += 1
            result[candidate] = default_scrub(item, key=original)
        return result
    if isinstance(value, (list, tuple, set)):
        return [default_scrub(item, key=key) for item in value]
    try:
        json.dumps(value)
    except (TypeError, ValueError):
        return scrub_string(repr(value))
    return value


# ---------------------------------------------------------------------------
# "Would scrubbing change this?" -- the question the artifact gate asks
# ---------------------------------------------------------------------------
# The gate only records whether the key-name tier WOULD change something (`secret_gate._findings`). On a 20 MB file that
# cost as much as a full scrub, because `_KEYED_VALUE` matches every `key: value` pair and re-scrubs each value. The
# server can say where a change is even possible (an accelerator, see
# `probe.foundation.transcripts.credential_scan.credential_scan.Windows`), and `scrub_changes` reads only there.

#: A key `is_sensitive_key` could accept, up to its separator. Case-insensitive and a SUPERSET: every sensitive spelling
#: (`apiKey`, `X-Amz-Signature`, `hub_token`, `AWS_ACCESS_KEY_ID`) contains one of these stems, and the exact test runs
#: on whatever this finds.
_KEY_STEM = re.compile(
    r"(?i)(?:token|secret|passw|pwd|credential|cookie|authorization|sig"
    r"|api[^a-z0-9]*key|private[^a-z0-9]*key|aws[^a-z0-9]*access|wandb)"
)
_SENSITIVE_KEY_HINT = re.compile(_KEY_STEM.pattern + r"[A-Za-z0-9_.\\-]*[\"']?\s*[:=]")
#: What follows a stem in it, with or without the separator.
_AFTER_STEM = re.compile(r"(?i)[A-Za-z0-9_.\\-]*(?P<separator>[\"']?\s*[:=])?")

#: How far before its separator a sensitive key can start, and how far past it
#: a value can run, for the exact `_KEYED_VALUE` test around a hint. Accepted
#: limits, like the server's `fast_scan._CAP` (also 8K): a key name over 256
#: characters or a value over 8K is read by the plain path only.
_KEY_REACH = 256
_VALUE_REACH = 8_192


@functools.lru_cache(maxsize=1)
def scrub_hint() -> re.Pattern[str]:
    """Anything in ONE string that `scrub_string` could act on -- a superset.

    Built from the scanner's own keyword lists so the two cannot drift: a new
    rule's keyword is a new hint. Escapes, NUL, brackets (a nested JSON value)
    and URLs are the non-keyword ways a string changes.
    """
    from probe.foundation.transcripts.credential_scan.decoding import _MARKDOWN_ESCAPE
    from probe.foundation.transcripts.credential_scan.rules import _RULES
    from probe.foundation.transcripts.credential_scan.shapes import _ANCHOR_KEYWORDS

    literals = sorted(
        {keyword for rule in _RULES for keyword in rule.keywords}
        | set(_ANCHOR_KEYWORDS)
        | {"password", "passwd", "pwd", "credential", "cookie", "authorization", "sig",
           "wandb", "bearer", "basic", "://", "sk-", "pk-", "rk-", "ros_", "probe_", "xox"},
        key=len,
        reverse=True,
    )
    return re.compile(
        "(?i)" + "|".join(re.escape(literal) for literal in literals)
        + r"|gh[pousr]_|api[^a-z0-9]*key|private[^a-z0-9]*key|aws[^a-z0-9]*access"
        + r"|%[0-9a-f]{2}|\\u[0-9a-f]{4}|\\x[0-9a-f]{2}|\x1b|[\u200b-\u200d\ufeff]|\x00|[{\[]|"
        + _MARKDOWN_ESCAPE.pattern
    )


_sensitive_key = functools.lru_cache(maxsize=65_536)(lambda key: is_sensitive_key(key))


def scrub_changes(
    value: str, *, accel: Any = None, _depth: int = 0, _scanned: bool = False
) -> bool:
    """`scrub_string(value) != value`, reading only where a change is possible.

    Without an accelerator (every researcher's machine) this IS that
    comparison. With the server's it mirrors `scrub_string` step for step --
    NUL view, escape view, JSON document, then the regex passes -- but each
    regex pass reads only the stretches the accelerator names, and a JSON
    document is walked once, re-scrubbing only sensitive keys and strings that
    carry a hint. `_scanned` is the caller saying `scan(value)` already found
    nothing, so the `redact` step could change nothing either.
    """
    from probe.foundation.transcripts.credential_scan.credential_scan import _ACCEL_MIN_CHARS, scan
    from probe.foundation.transcripts.credential_scan.decoding import _ESCAPE_REACH, _snap, decode_layer
    from probe.foundation.transcripts.credential_scan.escaped import find_escaped
    from probe.foundation.transcripts.credential_scan.quick import _merge
    from probe.foundation.transcripts.credential_scan.windows import _matches, find_neighbourhoods
    from probe.sdk.escaped_secrets import WORDS_IN_STRINGS, read_level_values, scrub_embedded_url

    if accel is None or len(value) < _ACCEL_MIN_CHARS:
        return scrub_string(value, _depth=_depth) != value
    windows = accel(value)
    if windows is None:
        return scrub_string(value, _depth=_depth) != value
    if "\x00" in value and scrub_changes(value.replace("\x00", ""), accel=accel, _depth=_depth):
        return True
    # Each escape's neighbourhood, not the whole text: text far from every
    # escape decodes to itself, and the passes below read it as-is. The
    # accepted limit is `secrets._ESCAPE_REACH`'s.
    for lo, hi in find_neighbourhoods(_matches(_ENCODED_ESCAPE, value, windows), len(value), _ESCAPE_REACH):
        if _depth >= 4:
            raise ValueError("encoded content exceeds scrubber nesting limit")
        lo, hi, _, _ = _snap(value, lo, hi)
        region = value[lo:hi]
        decoded = decode_layer(region)
        if decoded != region and scrub_changes(decoded, accel=accel, _depth=_depth + 1):
            return True
    if value.lstrip().startswith(("{", "[")):
        try:
            document = json.loads(value)
        except (ValueError, TypeError):
            pass
        except MemoryError:
            # Too big to hold as objects (~26 bytes a byte for `[{},{},...]`):
            # read it as text by the passes below. Under the multipart
            # verifier's memory cap (`app/security/capped_inspection.py`) the
            # alternative is no answer at all, findings already made included.
            pass
        else:
            return _json_changes(document, accel, scanned=_scanned)
    if next(find_escaped(value, read_level_values, more_words=WORDS_IN_STRINGS), None) is not None:
        return True
    for match in _matches(_EMBEDDED_URL, value, windows):
        if scrub_embedded_url(match.group(0)) != match.group(0):
            return True
    if next(_matches(_AUTH_VALUE, value, windows), None) is not None:
        return True
    if not _scanned and scan(value, _accel=scan_accelerator(value, accel)):
        return True
    hints = windows(_SENSITIVE_KEY_HINT)
    if hints is None:
        keyed = None
    else:
        spans = _merge(
            [(max(0, lo - _KEY_REACH), min(len(value), hi + _VALUE_REACH)) for lo, hi in hints]
        )

        def keyed(_pattern: re.Pattern[str]) -> list[tuple[int, int]]:
            return spans
    for match in _matches(_KEYED_VALUE, value, keyed):
        # A sensitive key can change here, and so can a plain key whose value holds a sensitive
        # pair of its own (`config='api_key=abc'`): this match consumed it, and `_keyed` scrubs it.
        # All else in that value (a URL, a finding, an escape) the other passes read in this text.
        if not is_sensitive_key(match.group("key")):
            nested = match.group("value")
            # `in` first: a C scan, where most values (numbers, words) end it.
            if not (("=" in nested or ":" in nested) and _SENSITIVE_KEY_HINT.search(nested)):
                continue
        if _keyed(match) != match.group(0):
            return True
    if next(_find_escaped_values(value, _matches(_ESCAPED_KEY, value, keyed)), None) is not None:
        return True
    return any(next(_matches(p, value, windows), None) is not None for p in (_TOKEN_PREFIXED, _ESCAPED_TOKEN_PREFIXED))


#: The accelerated `scan` keeps a regex match per escape for the whole text. A text with more than one per this many
#: characters is scanned in the scanner's own 64K windows instead: the same answer, slower, in far less memory. 4 MiB,
#: accelerated against windowed, an escape every N characters: N=3 (`%41`) 443 MiB 2.4 s against 7 MiB 3.3 s; N=16
#: 181 MiB 0.95 s against 2.9 MiB 1.8 s; N=64 59 MiB 0.49 s against 0.9 MiB 1.44 s; N=119 0.41 s against 1.43 s.
_ACCEL_CHARS_PER_ESCAPE = 64


def scan_accelerator(text: str, accel: Any) -> Any:
    """`accel` for a `scan` of `text` that decodes escapes, or None when `text` is too dense in them
    (`_ACCEL_CHARS_PER_ESCAPE`). Counting stops one past the limit: one regex step per 64 characters at most."""
    if accel is None:
        return None
    from probe.foundation.transcripts.credential_scan.decoding import _ENCODED_CHAR

    limit = len(text) // _ACCEL_CHARS_PER_ESCAPE
    dense = next(itertools.islice(_ENCODED_CHAR.finditer(text), limit, None), None) is not None
    return None if dense else accel


#: What can change a string that has no `:` or `=`: every rule a plain word triggers (`token`, `secret`...) needs a
#: separator after it, so only vendor prefixes, escapes, control characters, a nested document, a PEM or JWT can.
_UNSEPARATED = re.compile(
    r"(?i)-----begin|eyj|akia|asia|abia|acca|sk-|pk-|rk-|gh[pousr]_|github_pat_|ros_|probe_|xox"
    r"|hf_|aiza|_live_|glpat-|npm_|wandb|t3blbkfj|hooks\.slack\.com|%[0-9a-f]{2}|\\[ux][0-9a-f]{2}|\\{1,4}[`*_~\[\]\-.+=/]"
    r"|[\x00\x1b\u200b-\u200d\ufeff]|^\s*[{\[]",
    re.MULTILINE,
)
#: A run `_BASE64` could decode into a credential.
_BASE64_RUN = re.compile(r"[A-Za-z0-9+/_-]{24}")


def _string_could_change(text: str, unseparated: bool, base64_run: bool, *, scanned: bool) -> bool:
    """A cheap necessary condition for `scrub_string(text) != text`, given
    whether `_UNSEPARATED` and `_BASE64_RUN` occur in it.

    With `scanned`, the document these strings came from was scanned as raw
    JSON and found clean, so a base64 run in a string was already decoded and
    read there -- unless JSON escaping changed its characters.
    """
    if ":" in text or "=" in text or unseparated:
        return True
    if scanned and text.isascii() and text.isprintable() and '"' not in text and "\\" not in text:
        return False
    return base64_run


def _json_changes(document: Any, accel: Any, *, scanned: bool = False) -> bool:
    """`default_scrub(document) != document` without scrubbing every string.

    A value under a sensitive key is judged exactly, subtree and all. Every
    other change is a STRING change -- a key or a leaf that `scrub_string`
    rewrites -- and a string can only change if it carries a hint. So: collect
    the strings, find the hinted ones in one accelerated pass over all of them,
    and scrub only those.
    """
    strings: list[str] = []

    def walk(value: Any, key: str) -> bool:
        if value is None or isinstance(value, bool):
            return False
        if _sensitive_key(key.replace("\x00", "")):
            return default_scrub(value, key=key) != value
        if isinstance(value, (int, float)):
            return False
        if isinstance(value, str):
            strings.append(value)
            return False
        if isinstance(value, dict):
            for item_key, item in value.items():
                original = str(item_key)
                strings.append(original)
                if walk(item, original):
                    return True
            return False
        if isinstance(value, list):
            return any(walk(item, key) for item in value)
        return default_scrub(value, key=key) != value

    if walk(document, ""):
        return True
    if not strings:
        return False
    # "\n" cannot extend a hint across two strings: no hint spans a newline
    # except by way of `[^a-z0-9]?`, and a spurious hit only costs one exact
    # scrub of an innocent string.
    joined = "\n".join(strings)
    windows = accel(joined)
    spans = windows(scrub_hint()) if windows is not None else None
    if spans is None:
        return any(scrub_string(text) != text for text in strings)
    starts: list[int] = []
    offset = 0
    for text in strings:
        starts.append(offset)
        offset += len(text) + 1
    def containing(found: list[tuple[int, int]] | None, pattern: re.Pattern[str]) -> set[int]:
        if found is None:  # an accelerator that does not index it: ask each string
            return {i for i, text in enumerate(strings) if pattern.search(text)}
        indices: set[int] = set()
        for lo, hi in found:
            first = max(bisect.bisect_right(starts, lo) - 1, 0)
            indices.update(range(first, bisect.bisect_left(starts, hi)))
        return indices

    hinted = containing(spans, scrub_hint())
    if not hinted:
        return False
    unseparated = containing(windows(_UNSEPARATED), _UNSEPARATED)
    base64_runs = containing(windows(_BASE64_RUN), _BASE64_RUN)
    # Each hinted string once -- a 160 KB base64 image spells `sig` or `aws` by
    # chance dozens of times -- and through `scrub_changes`, so a long one is
    # itself read only where it could change.
    return any(
        scrub_changes(strings[index], accel=accel)
        for index in sorted(hinted)
        if _string_could_change(
            strings[index], index in unseparated, index in base64_runs, scanned=scanned
        )
    )


# ---------------------------------------------------------------------------
# Free text (exception messages)
# ---------------------------------------------------------------------------
# Diagnostic prose additionally removes home paths; ordinary SDK values keep
# paths, UUIDs and content hashes because they are needed to reproduce runs.

#: Home-anchored absolute paths. The username is the leak, and so is the project
#: directory name -- an unreleased codename is exactly the kind of thing that
#: shows up in a traceback and must not show up in a report.
_HOME_PATH = re.compile(
    r"(?:/(?:Users|home)/[^/\s'\"]+|[A-Za-z]:\\Users\\[^\\\s'\"]+)(?:[/\\][^\s'\"]*)?"
)
#: Vendor-prefixed credentials, matched by their published shapes.
_TOKEN_PREFIXED = re.compile(
    r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{8,}"
    r"|\bgh[pousr]_[A-Za-z0-9]{16,}"
    r"|\b(?:ros|probe)_(?:pat|ing|svc)_[A-Za-z0-9]{6,}"
    r"|\bxox[abposr]-[A-Za-z0-9-]{10,}"
    r"|\bAKIA[0-9A-Z]{16}\b"
)
#: The same with Markdown's backslashes before a `_` or `-`.
_ESCAPED_TOKEN_PREFIXED = re.compile(
    r"\b(?:sk|pk|rk)\\{0,4}-(?:[A-Za-z0-9_-]|\\{1,4}[_-]){8,}"
    r"|\bgh[pousr]\\{1,4}_[A-Za-z0-9]{16,}"
    r"|\b(?:ros|probe)\\{0,4}_(?:pat|ing|svc)\\{0,4}_[A-Za-z0-9]{6,}"
    r"|\bxox[abposr]\\{0,4}-(?:[A-Za-z0-9-]|\\{1,4}-){10,}"
)
#: `KEY=VALUE`, `KEY: VALUE`, `'KEY': 'VALUE'` where KEY reads as a secret.
_ENCODED_ESCAPE = re.compile(r"%[0-9a-fA-F]{2}|\\u[0-9a-fA-F]{4}")
_AUTH_VALUE = re.compile(
    r"(?i)(\bauthorization[\"']?\s*[:=]\s*[\"']?(?:Bearer|Basic)\s+)"
    r"((?:[^\s\"'<>;,\\]|\\+(?![\\\"'nrt]))+)"
)
_ENV_NAME = r"(?:'[A-Za-z_][A-Za-z0-9_]*'|\"[A-Za-z_][A-Za-z0-9_]*\")"
_ENV_LOOKUP = re.compile(
    r"os\.(?:environ[ \t]*\[[ \t]*" + _ENV_NAME + r"[ \t]*\]"
    r"|getenv[ \t]*\([ \t]*" + _ENV_NAME + r"[ \t]*\))"
)
_VALUE_TEXT = (
    # Keep an environment expression's whole RHS together. Only a complete
    # lookup is indirect; concatenation/default literals remain credential data.
    r"(?P<value>os\.(?:environ|getenv)\b[^\r\n;]*|\$\{[A-Za-z_][A-Za-z0-9_]*\}|\"(?:\\.|[^\"\\])*(?:\"|$)|'(?:\\.|[^'\\])*(?:'|$)|(?:\\.|[^\s,&;)}\]\"'\\])+)"
)
_VALUE = re.compile(_VALUE_TEXT)
_SEPARATED_VALUE = r"(?P=q)\s*[:=]\s*" + _VALUE_TEXT
#: Its start alone, before the value is read; `value` is empty.
_VALUE_START = r"(?P=q)\s*[:=]\s*(?P<value>)(?=[^\s,&;)}\]])"
#: The name of a pair. Never the `redacted` of a marker: `<redacted:jwt>|cookie:` took the next name for its value.
_KEY = r"(?<![A-Za-z0-9_.-])(?!redacted:[a-z0-9-]+>)(?P<q>['\"]?)(?P<key>[A-Za-z_][A-Za-z0-9_.-]*)"
_KEYED_VALUE = re.compile(_KEY + _SEPARATED_VALUE)
_KEYED_NAME = re.compile(_KEY + _VALUE_START)
#: The same for a key that may hold Markdown escapes (`api\\_key`).
_ESCAPED_KEY = re.compile(
    r"(?<![A-Za-z0-9_.-])(?P<q>['\"]?)(?P<key>(?:[A-Za-z_]|\\{1,4}[_.-])(?:[A-Za-z0-9_.-]|\\{1,4}[_.-])*)"
)
_ESCAPED_KEYED_VALUE = re.compile(
    _ESCAPED_KEY.pattern
    + _SEPARATED_VALUE.replace(r"[A-Za-z_][A-Za-z0-9_]*\}", r"(?:[A-Za-z_]|\\{1,4}_)(?:[A-Za-z0-9_]|\\{1,4}_)*\}")
)
_ESCAPED_NAME = re.compile(_ESCAPED_KEY.pattern + _VALUE_START)
#: A marker that a name directly follows (`<redacted:jwt>|key=`): it took the name for its own value.
_AFTER_MARKER = re.compile(r"<redacted[:a-z0-9-]*>[^\w\s\\]{0,8}\Z")
_MARKER_REACH = 64
#: A value already hidden, with the quotes of the JSON string it is in.
_HIDDEN_IN_STRING = re.compile(r"(?P<open>\\+[\"'])?<redacted[:a-z0-9-]*>(?P<close>\\+[\"'])?")
_CLOSING_QUOTE = re.compile(r"(?<!\\)\\+[\"']\Z")
#: How long a value under a plain word (`token: a\\_b`) is read again: the name after it reads the rest once more.
_PLAIN_WORD_REACH = 1_024
#: A value typed in angle brackets: a key, or the `<YOUR_KEY>` of an example.
_BRACKETED_PAIR = re.compile(_ESCAPED_KEY.pattern + r"(?P=q)\s*[:=]\s*&lt;(?P<value>(?:\\.|[^\s&<>\"'\\])+)&gt;")


def _indirect_value(value: str, *, allow_lookup: bool = True) -> bool:
    from probe.foundation.transcripts.credential_scan.decoding import decode_markdown

    value = decode_markdown(value)  # `${OPENAI\\_API\\_KEY}`, as a note holds it
    if allow_lookup and _ENV_LOOKUP.fullmatch(value.strip()):
        from probe.foundation.transcripts.credential_scan.credential_scan import redact

        # An environment reference is not a waiver for a recognizable credential
        # embedded in its variable name.
        return not _TOKEN_PREFIXED.search(value) and not redact(value)[1]
    return value == "" or bool(re.fullmatch(
        r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*|<redacted(?::[a-z0-9-]+)?>",
        value,
    ))


#: Characters an opaque credential is drawn from: base64, base64url, hex, JWT. Arithmetic and prose leave it at once
#: (`$<<60*0.1=6>>6.`).
_CREDENTIAL_ALPHABET = re.compile(r"[A-Za-z0-9+/=_.~-]+")
#: Below this, words and small integers dominate and shape says nothing: a tokenizer id (`50257`), a count (`12`).
_PLAIN_WORD_MIN_LEN = 6
#: `_ENTROPY_MIN` in the tap scanner: what separates an opaque value from English written in one character class.
_PLAIN_WORD_ENTROPY_MIN = 3.5


def _credential_shaped(value: str) -> bool:
    """Does this value look like key material rather than prose or arithmetic?

    Only consulted for `_PLAIN_WORD_KEYS`, where the name alone is ambiguous. The value must stay inside the credential
    alphabet, be long enough that identifiers do not dominate, and either MIX character classes or be high-entropy.
    `hunter2` and `deadbeefdeadbeef` pass; `chocolate`, `flour`, `12345` and `$<<60*0.1=6>>6.` do not.
    """
    from probe.foundation.transcripts.credential_scan.decoding import decode_markdown
    from probe.foundation.transcripts.credential_scan.values import shannon_entropy

    value = decode_markdown(value)
    if len(value) < _PLAIN_WORD_MIN_LEN or not _CREDENTIAL_ALPHABET.fullmatch(value):
        return False
    classes = (
        any(c.islower() for c in value)
        + any(c.isupper() for c in value)
        + any(c.isdigit() for c in value)
    )
    return classes >= 2 or shannon_entropy(value) >= _PLAIN_WORD_ENTROPY_MIN


def _is_secret_value(key: str, value: str, *, is_quoted: bool, is_readable: bool = True) -> bool:
    """Whether the sensitive `key` has a live secret for its `value` (without its quotes). `is_readable`: no Markdown
    escape is left in it."""
    if is_readable and _indirect_value(value, allow_lookup=not is_quoted):
        return False
    # An ordinary English word before `=` is a credential slot only when the
    # VALUE is also key-shaped -- the same test `default_scrub` applies to a
    # dictionary key. URL query parameters keep the name-only rule, because
    # there the name is machine syntax rather than a word in a sentence.
    return not _plain_word_key(key) or (is_readable and _credential_shaped(value))


def _find_marker_end(text: str, start: int) -> int | None:
    """Where the marker in its own quotes (`\\"<redacted>\\"`) that starts at `start` ends; None for anything else."""
    hidden = _HIDDEN_IN_STRING.match(text, start)
    return hidden.end() if hidden and hidden["open"] and hidden["close"] else None


def get_hidden_length(value: str) -> int | None:
    """Where a value already hidden ends, at the closing `\\"` of its string; None for one that still shows something."""
    end = _find_marker_end(value, 0)
    if end is None and _HIDDEN_IN_STRING.fullmatch(value):
        return len(value)
    return end


def _keyed(match: re.Match[str], *, is_typed: bool = False) -> str:
    """The pair with its value hidden, if that is one to hide. `is_typed`: read it through its Markdown escapes."""
    if not is_sensitive_key(match.group("key")):
        # A generic prefix such as `https:` must not consume a later
        # `?token=...` in malformed URLs or embedded assignments.
        prefix = match.group(0)[:match.start("value") - match.start()]
        return prefix + scrub_string(match.group("value"))
    from probe.foundation.transcripts.credential_scan import _MARKDOWN_ESCAPE, read_pair_count

    if count := read_pair_count(match):
        rest = match.start("value") + count
        return match.string[match.start():rest] + scrub_string(match.string[rest:match.end()])
    value = match.group("value")
    if (end := get_hidden_length(value)) is not None:
        rest = match.start("value") + end
        return match.string[match.start():rest] + scrub_string(match.string[rest:match.end()])
    quoted = value[:1] in ("'", '"')
    if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
        value = value[1:-1]
    is_readable = is_typed or _MARKDOWN_ESCAPE.search(value) is None
    if not _is_secret_value(match.group("key"), value, is_quoted=quoted, is_readable=is_readable):
        return match.group(0)
    # A bare value never opened the `\\"` it ends with: that closes the JSON string it is in.
    closing = None if quoted or value[:1] == "\\" else _CLOSING_QUOTE.search(value)
    return f"{match.group('q')}{match.group('key')}{match.group('q')}=<redacted>{closing[0] if closing else ''}"


def scrub_text(value: str, *, max_chars: int | None = None) -> str:
    """Scrub diagnostic prose, including home paths, then bound its size."""
    if not isinstance(value, str):
        value = str(value)
    scrubbed = scrub_string(value)
    # The backslashes a path ends with belong to the quote of the JSON string it is in.
    scrubbed = _HOME_PATH.sub(lambda path: "<path>" + path[0][len(path[0].rstrip("\\")):], scrubbed)
    if max_chars is not None and len(scrubbed) > max_chars:
        scrubbed = scrubbed[:max_chars] + f"...<+{len(scrubbed) - max_chars} chars>"
    return scrubbed
