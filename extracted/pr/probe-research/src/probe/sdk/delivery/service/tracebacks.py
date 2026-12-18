"""format_traceback: an exception's traceback for a service's loop, never reading a source file. `traceback` reads and
stats each frame's file (`linecache`): from a venv on a home that stopped answering, that held the loop (G1d)."""

from __future__ import annotations

import traceback

#: How a chained exception is joined to the one it led to (`traceback`'s own words).
_CAUSE = "\nThe above exception was the direct cause of the following exception:\n\n"
_CONTEXT = "\nDuring handling of the above exception, another exception occurred:\n\n"
#: The same frame this many times in a row, then one line for the rest (`traceback`'s recursion rule).
_REPEATS_SHOWN = 3
#: An exception group's members shown, and groups inside groups (`traceback`'s own limits).
_GROUP_WIDTH = 15
_GROUP_DEPTH = 10
#: A whole traceback's most lines and characters: a backstop past which nothing more is walked.
MAX_FORMATTED_LINES = 2000
MAX_FORMATTED_CHARS = 200_000
#: The lines a traceback keeps in the log (its end: the exception is its last line).
MAX_LOGGED_LINES = 200
#: asyncio's context keys its default handler also prints (a repr reads no file).
_CONTEXT_KEYS = ("future", "task", "handle", "protocol", "transport", "socket")


class _Text:
    """One traceback's text as it is written: the exceptions already shown (shared by the chain and every group
    member, as `traceback`'s `_seen` is) and the room left. Once full it takes nothing more, so a cyclic or wide graph
    costs at most MAX_FORMATTED_LINES lines of work."""

    def __init__(self) -> None:
        self.seen: set = set()
        self.parts: list = []
        self.indent = ""
        self.lines = 0
        self.chars = 0
        self.is_full = False

    def add(self, text: str) -> None:
        if self.is_full or not text:
            return
        if self.indent:
            text = "".join(f"{self.indent}{line}\n" for line in text.splitlines())
        self.lines += text.count("\n")
        self.chars += len(text)
        if self.lines > MAX_FORMATTED_LINES or self.chars > MAX_FORMATTED_CHARS:
            self.is_full = True
            return
        self.parts.append(text)


def format_traceback(exc: BaseException) -> str:
    """`traceback.format_exception`'s text, its chain and a group's members included, without the source lines (file,
    line and function still name each frame). An exception already shown is not shown again. Stdlib only, no I/O,
    never raises: past MAX_FORMATTED_LINES, or where walking it raised (an `exceptions` that raises), it is cut, still
    ending with `exc` itself."""
    text = _Text()
    cut = f"at {MAX_FORMATTED_LINES} lines or {MAX_FORMATTED_CHARS} characters"
    try:
        _write(text, exc, 0)
    except Exception as broken:  # noqa: BLE001 -- a handler's report never fails on the exception it reports
        text.is_full = True
        cut = f"where reading it raised {type(broken).__qualname__}"
    if text.is_full:
        text.parts.append(f"... (traceback cut {cut})\n")
        try:
            said = _describe(exc)[:2000].rstrip("\n")
        except Exception:  # noqa: BLE001 -- the cut line itself never raises: the type's name, at least
            said = type(exc).__qualname__
        text.parts.append(said + "\n")
    return "".join(text.parts)


def _write(text: _Text, exc: BaseException, depth: int) -> None:
    """`exc` and its chain, the first cause first, as `traceback` prints it. The chain stops at an exception already
    shown, and only an exception shown for the first time shows its group's members."""
    chain: list = []
    current: BaseException | None = exc
    joint = ""
    while current is not None:
        chain.append((current, joint, id(current) not in text.seen))
        text.seen.add(id(current))
        if current.__cause__ is not None:
            current, joint = current.__cause__, _CAUSE
        elif current.__context__ is not None and not current.__suppress_context__:
            current, joint = current.__context__, _CONTEXT
        else:
            current = None
        if current is not None and id(current) in text.seen:
            current = None
    for current, joint, first in reversed(chain):
        if text.is_full:
            return
        if current.__traceback__ is not None:
            text.add("Traceback (most recent call last):\n")
            _write_frames(text, current.__traceback__)
        text.add(_describe(current))
        if first:
            _write_members(text, current, depth)
        elif (members := _get_members(current)) is not None:  # shown above: its description alone reads as empty
            text.add(f"  | (its {len(members)} member{' is' if len(members) == 1 else 's are'} shown above)\n")
        text.add(joint)


def _write_frames(text: _Text, tb) -> None:
    """One line a frame; a run of the same frame (a recursion) past _REPEATS_SHOWN as one line, as `traceback` does."""
    last, count = None, 0
    for frame, line in traceback.walk_tb(tb):
        if text.is_full:
            return
        key = (frame.f_code.co_filename, line, frame.f_code.co_name)
        if key == last:
            count += 1
        else:
            text.add(_say_repeats(count))
            last, count = key, 1
        if count <= _REPEATS_SHOWN:
            text.add(f'  File "{key[0]}", line {key[1]}, in {key[2]}\n')
    text.add(_say_repeats(count))


def _say_repeats(count: int) -> str:
    hidden = count - _REPEATS_SHOWN
    return f"  [Previous line repeated {hidden} more time{'s' if hidden > 1 else ''}]\n" if hidden > 0 else ""


def _write_members(text: _Text, exc: BaseException, depth: int) -> None:
    """An exception group's members (3.11+), each indented under its number, at most _GROUP_WIDTH."""
    members = _get_members(exc)
    if members is None:
        return
    if depth >= _GROUP_DEPTH:
        text.add("  | ... (groups nested too deep)\n")
        return
    for number, member in enumerate(members[:_GROUP_WIDTH], 1):
        if isinstance(member, BaseException):
            text.add(f"  +---------------- {number} ----------------\n")
            outer, text.indent = text.indent, text.indent + "  | "
            try:
                _write(text, member, depth + 1)
            finally:
                text.indent = outer
    if len(members) > _GROUP_WIDTH:
        text.add(f"  +---------------- ... ----------------\n  | and {len(members) - _GROUP_WIDTH} more\n")


def _get_members(exc: BaseException) -> list | tuple | None:
    """An exception group's members (3.11+), or None for any other exception."""
    members = getattr(exc, "exceptions", None)
    return members if isinstance(members, (list, tuple)) and hasattr(exc, "derive") else None


def _describe(exc: BaseException) -> str:
    """A traceback's last line (`module.Name: message`) and its notes. Not `traceback.format_exception_only`: it
    extracts the stacks of the whole chain, which stats their files."""
    kind = type(exc)
    name = kind.__qualname__
    if kind.__module__ not in ("__main__", "builtins"):
        name = f"{kind.__module__}.{name}"
    words = _to_safe_text(exc, "<exception str() failed>")
    try:
        notes = getattr(exc, "__notes__", None)
        notes = ([_to_safe_text(note, "<note str() failed>") for note in notes]
                 if isinstance(notes, (list, tuple)) else [])
    except Exception:  # noqa: BLE001 -- a `__notes__` whose read or iteration raises: said, as `traceback` does
        notes = ["<__notes__ failed>"]
    return "".join(f"{line}\n" for line in [f"{name}: {words}" if words else name, *notes])


def _to_safe_text(value: object, failed: str, to_text=str) -> str:
    try:
        return str.__str__(to_text(value))  # a plain `str`: a subclass's own `__format__` / `__len__` may raise
    except Exception:  # noqa: BLE001 -- traceback's own way: said, never raised
        return failed


def log_loop_exception(log, context: dict) -> None:
    """A loop's exception handler (`loop.set_exception_handler`) for a service with no report of its own: what
    asyncio's default says, but its traceback without source lines (the default reads them). Never raises."""
    try:
        exc = context.get("exception")
        log(f"loop: {context.get('message') or 'unhandled exception in the event loop'}")
        for key in _CONTEXT_KEYS:
            if context.get(key) is not None:
                log(f"  {key}: {_to_safe_text(context[key], '<repr() failed>', repr)}")
        if isinstance(exc, BaseException):
            for line in format_traceback(exc).rstrip().splitlines()[-MAX_LOGGED_LINES:]:
                log(f"  {line}")
    except Exception:  # noqa: BLE001 -- the handler never raises
        pass
