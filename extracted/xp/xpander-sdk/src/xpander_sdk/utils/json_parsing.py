import ast
import json
import re
from typing import Any, Optional

# A stray XML/antml tool-call close-tag fragment left glued to the end of a JSON
# payload string (e.g. `{"body_params":{...}}</invoke>`). The model occasionally
# emits its call delimiter INTO the argument value; without trimming it, the string
# fails the "ends with }/]" gate and never reaches any parse tier.
_TRAILING_TAG_FRAGMENT = re.compile(r"(?:\s*</[A-Za-z][^<>]*>)+\s*$")


def strip_trailing_tag_fragment(value: str) -> str:
    """Drop a trailing XML/antml tag fragment after the last JSON closer, so a
    tag-suffixed payload string still parses. No-op when the string already ends
    cleanly or has no closing bracket to anchor on."""
    s = value.rstrip()
    if s.endswith(("}", "]")):
        return s
    idx = max(s.rfind("}"), s.rfind("]"))
    if idx == -1:
        return s
    tail = s[idx + 1:]
    if tail and _TRAILING_TAG_FRAGMENT.fullmatch(tail):
        return s[: idx + 1]
    return s


_COMPLETE_VALUE_ENDINGS = ("}", "]", '"', "true", "false", "null")


def close_unbalanced_tail(text: str) -> Optional[str]:
    """Append the closers a JSON string is missing at its end, or None when that cannot help.

    Scans with string and escape awareness. A closer that does not match the open
    bracket, or a string that ends inside a quoted value, is not repairable.
    """
    stack: list[str] = []
    in_str = escape = False
    for ch in text:
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if not stack or stack.pop() != ch:
                return None
    stripped = text.rstrip()
    # only a completed value may end the text: after a comma, an opener, a colon or
    # inside a number or literal, closing it would drop or change data silently
    if in_str or not stack or not stripped.endswith(_COMPLETE_VALUE_ENDINGS):
        return None
    return stripped + "".join(reversed(stack))


def parse_structured_string(value: str, close_tail: bool = False) -> Optional[Any]:
    """Parse a string that plausibly encodes a dict/list, returning None on failure.

    Four tiers, mirroring the leniency LLM tool-call payloads need in practice:
    strict JSON, then ``strict=False`` (literal newlines/tabs in string values),
    then a Python literal (single quotes), then unescaped-quote repair (heredoc
    content with interior double quotes). The repair treats a quote followed by
    ``,:}]`` as a real terminator, so it recovers single-quoted tokens like
    ``print("x")`` but not multi-arg ``print("a", "b")`` (those still return
    None - same loud failure as before). Plain text never parses; returns None.

    ``close_tail`` adds a last tier that closes brackets left open at the end. It
    is for nested argument fields only: a whole payload that stops early was cut
    off by the output limit and must not run with its content missing.
    """
    stripped = strip_trailing_tag_fragment(value.strip())
    if not stripped.startswith(("{", "[")):
        return None
    if not stripped.endswith(("}", "]")):
        return _parse_closed_tail(stripped) if close_tail else None
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, (dict, list)):
            return parsed
    except Exception:
        pass
    try:
        parsed = json.loads(stripped, strict=False)
        if isinstance(parsed, (dict, list)):
            return parsed
    except Exception:
        pass
    try:
        parsed = ast.literal_eval(stripped)
        if isinstance(parsed, (dict, list, tuple)):
            return list(parsed) if isinstance(parsed, tuple) else parsed
    except Exception:
        pass
    try:
        parsed = json.loads(_repair_unescaped_quotes(stripped), strict=False)
        if isinstance(parsed, (dict, list)):
            return parsed
    except Exception:
        pass
    if close_tail:
        return _parse_closed_tail(stripped)
    return None


def _parse_closed_tail(text: str) -> Optional[Any]:
    closed = close_unbalanced_tail(text)
    if closed is None:
        return None
    try:
        parsed = json.loads(closed, strict=False)
    except Exception:
        return None
    return parsed if isinstance(parsed, (dict, list)) else None


def _repair_unescaped_quotes(text: str) -> str:
    """Escape interior double quotes a model forgot to escape inside JSON string values.

    Bash heredocs / quoted prose inside a stringified payload defeat every strict
    parse tier. A quote inside a string counts as the real terminator only when
    the next non-whitespace char is valid JSON structure (,:}]) or end-of-input.
    """
    out: list[str] = []
    in_str = escape = False
    n = len(text)
    for i, ch in enumerate(text):
        if not in_str:
            if ch == '"':
                in_str = True
            out.append(ch)
            continue
        if escape:
            out.append(ch)
            escape = False
            continue
        if ch == "\\":
            out.append(ch)
            escape = True
            continue
        if ch == '"':
            j = i + 1
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j >= n or text[j] in ",:}]":
                in_str = False
                out.append(ch)
            else:
                out.append('\\"')
            continue
        out.append(ch)
    return "".join(out)
