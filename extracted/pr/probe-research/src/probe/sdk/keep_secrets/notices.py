"""What a write's answer said about keys: hidden, kept, or not known. Never the value, and never the reason beside it.

A CLI command collects them (`collect_notices`) and prints them once, at its end. A job warns once per run and field.
A drain records them in the journal (`recorded.py`) for the job's poll and the next command."""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from probe.generated.api_paths import FEEDBACK, SERVER_FEATURES

from ...foundation.keep_secrets import (
    KEEP_SECRETS_FEATURE,
    KEEP_SECRETS_HEADER,
    KEPT_HEADER,
    REDACTED_HEADER,
    SCAN_FAILED_RULE,
    Notice,
    NoticeField,
    parse_notice,
)
from ...foundation.request_identity.surface import Surface
from ...foundation.safe_warn import safe_warn
from .. import routes
from .keep_secrets import KEEP_SECRETS_ENV, KEEP_SECRETS_FLAG, can_server_keep, get_keep_reason
from .recorded import Reader, RecordedNotice, load_recorded, load_unsaid, record_hidden, record_unkept, take_recorded

#: The answer is an earlier try's, played back: it cannot say what this try kept (`idempotency` replays).
REPLAY_HEADER = "Idempotent-Replay"
#: The rule a client-side scrub is told under: it knows the shape, not which rule matched.
CLIENT_SCRUB_RULE = "looks-like-a-key"

#: How long a drain trusts the server's answer about keeping text: a deploy in between may change it.
_CAN_KEEP_SECONDS = 300.0

#: Fields one notice names; the rest are counted.
MAX_SHOWN_FIELDS = 5
MAX_SHOWN_PATH_CHARS = 160
_MAX_FIELDS = 1000
_CONFIG_PATH = re.compile(r"(?:^|/)config(?:/|$)")
#: Stores its text as sent, unchecked, so its answer cannot say what was kept.
_UNCHECKED_ROUTE = FEEDBACK
_PANE_ROUTE = re.compile(r"/(?:panes|visuals)(?:/|$)")
_KEPT_ONCE_ADVICE = "A config, pane or visual needs it again on each later save."
_LOCK = threading.RLock()
_WARNED: set[tuple[str, str]] = set()


@dataclass
class _Tally:
    """Fields told once each, and how many there were in all."""

    count: int = 0
    fields: dict[tuple[str, int | None], NoticeField] = field(default_factory=dict)

    def add(self, notice: Notice) -> None:
        self.count += notice.count
        for item in notice.fields:
            if len(self.fields) < _MAX_FIELDS:
                self.fields.setdefault((item.path, item.line), item)


@dataclass
class SecretNotices:
    """One command's answers about keys."""

    hidden: _Tally = field(default_factory=_Tally)
    kept: _Tally = field(default_factory=_Tally)
    #: Writes that asked to keep their text: sent, answered from an earlier try, queued for later.
    asked: int = 0
    replayed: int = 0
    queued: int = 0
    #: Does the server keep text on request? Read once, when a write that asked was not answered "kept"; None: not
    #: read, or no answer.
    can_server_keep: bool | None = None
    #: Something hidden is in a field the server replaces whole (`_is_kept_once`): a keep lasts for one save.
    is_kept_once: bool = False

    def to_lines(self) -> list[str]:
        """What to print, a line each; [] when nothing was hidden or asked."""
        lines = []
        if self.hidden.count:
            advice = "" if self.asked else f" Not keys? Add {KEEP_SECRETS_FLAG} \"<why>\" to the command."
            if not self.asked and self.is_kept_once:
                advice += f" {_KEPT_ONCE_ADVICE}"
            lines.append(f"Probe hid {_say_count(self.hidden)}: {_say_fields(self.hidden)}.{advice}")
        if self.kept.count:
            # "The reason": a command may record its own when nobody gave one (`probe run allow-file`).
            lines.append(f"Probe kept {_say_count(self.kept)}, exactly as sent, and recorded the reason: "
                         f"{_say_fields(self.kept)}.")
        if self.replayed and not self.kept.count:
            lines.append("Probe answered from an earlier try of this write, so it cannot say if the text was kept. "
                         "Read it back to check.")
        elif self.asked and not self.kept.count:
            if self.can_server_keep is False:
                lines.append(f"This Probe server does not know {KEEP_SECRETS_FLAG} yet: the write was saved, with any "
                             "text that looks like a key hidden.")
            elif self.can_server_keep is None:
                lines.append("Probe did not say if it can keep text, so it is not known if this write's text was kept. "
                             "Read it back to check.")
            elif not self.hidden.count:
                lines.append(f"Nothing in this write looked like a key, so {KEEP_SECRETS_FLAG} had nothing to keep.")
        if self.queued:
            lines.append(f"The queued write carries your {KEEP_SECRETS_FLAG} reason. If the Probe server cannot keep "
                         "text when it is sent, a later probe command says so.")
        return lines


_collected: SecretNotices | None = None


@contextmanager
def collect_notices() -> Iterator[SecretNotices]:
    """Collect this process's notices for the command to print, in place of a job's warnings."""
    global _collected
    before, _collected = _collected, SecretNotices()
    try:
        yield _collected
    finally:
        _collected = before


def is_command_running() -> bool:
    """Is this process a `probe` command, whose writes never read `PROBE_KEEP_SECRETS`?"""
    return _collected is not None


def stamp_queued_op(op: dict[str, Any], *runs: object) -> None:
    """A write goes to the queue: why its text is kept goes with it (`op["keep_secrets"]`), when its caller or one of
    ``runs``, the runs it names, asked."""
    reason = get_keep_reason(*runs)
    if reason is None:
        return
    op["keep_secrets"] = reason
    if _collected is not None:
        with _LOCK:
            _collected.queued += 1


def note_answer(transport: Any, method: str, path: str, sent: Mapping[str, str], answered: Mapping[str, str]) -> None:
    """Read one write's answer (``sent`` and ``answered``: its headers). Never raises: a notice never breaks a write."""
    try:
        hidden, kept = parse_notice(answered.get(REDACTED_HEADER)), parse_notice(answered.get(KEPT_HEADER))
        is_asked = sent.get(KEEP_SECRETS_HEADER) is not None and path != _UNCHECKED_ROUTE
        if not (is_asked or hidden or kept):
            return
        is_replay = is_asked and kept is None and answered.get(REPLAY_HEADER) is not None
        if _collected is not None:
            if is_asked and not kept and not is_replay and _collected.can_server_keep is None:
                _collected.can_server_keep = can_server_keep_over(transport)  # now: the command closes its client
            with _LOCK:
                _collected.asked += is_asked
                _collected.replayed += is_replay
                if kept:
                    _collected.kept.add(kept)
                if hidden:
                    _collected.hidden.add(hidden)
                    _collected.is_kept_once |= any(_is_kept_once(path, item) for item in hidden.fields)
            return
        run = routes.classify(method, path).run
        if hidden:
            _report_to_job(transport, run, hidden.fields)
        if is_asked and not kept and not is_replay:
            _record_if_unkept(transport, run)
    except Exception:  # noqa: BLE001 -- see the docstring
        return


def note_hidden(
    place: str, *, run: object = None, rule: str = CLIENT_SCRUB_RULE, line: int | None = None, transport: Any = None
) -> None:
    """This client hid something itself before sending, in ``place`` (plain words or a JSON pointer)."""
    try:
        found = NoticeField(place, (rule,), line)
        if _collected is not None:
            with _LOCK:
                _collected.hidden.add(Notice(1, (found,)))
        else:
            _report_to_job(transport, run, [found])
    except Exception:  # noqa: BLE001 -- see `note_answer`
        return


def _report_to_job(transport: Any, run: object, fields: Iterable[NoticeField]) -> None:
    """Warn in the job (once per run and field), or record for it when a drain in another process sent the write."""
    named = str(run) if run else ""
    record_dir = getattr(transport, "hidden_secrets_dir", None)
    if record_dir is not None:
        record_hidden(record_dir, named, fields)
    elif getattr(transport, "surface", Surface.SDK.value) == Surface.SDK.value:
        for item in fields:
            _warn_once(named, item)


def _record_if_unkept(transport: Any, run: object) -> None:
    """A drained write asked to keep its text and the answer says nothing: record it when the server cannot, or did
    not say. (A server that can had nothing to keep; a job's own send was warned when the run opened.)"""
    record_dir = getattr(transport, "hidden_secrets_dir", None)
    if record_dir is None:
        return
    known, asked_at = getattr(transport, "can_keep_answer", None) or (None, 0.0)
    if known is None or time.monotonic() - asked_at > _CAN_KEEP_SECONDS:
        known = can_server_keep_over(transport)
        transport.can_keep_answer = (known, time.monotonic())
    if known is not True:
        record_unkept(record_dir, str(run) if run else "", known)


def warn_recorded_hidden(journal_dir: Path, runs: set[str]) -> None:
    """The job's poll: one warning per field the journal records as hidden for one of ITS runs, and one when the server
    could not keep their text. Never raises."""
    try:
        for notice in load_recorded(journal_dir, runs) if runs else ():
            if notice.field is not None:
                _warn_once(notice.run, notice.field)
            else:
                _warn_unkept(notice.can_keep)
    except Exception:  # noqa: BLE001 -- see the docstring
        return


def take_recorded_lines(journal_dirs: Iterable[Path], reader: Reader) -> list[str]:
    """What the sends of queued writes hid, or could not keep, and no command has told ``reader`` yet: a line each, now
    said to it. Never raises."""
    return _to_recorded_lines(journal_dirs, lambda journal_dir: take_recorded(journal_dir, reader))


def describe_hidden_text(journals: Iterable[Any]) -> dict[str, list[str]]:
    """`probe outbox status`'s `hidden_text`: what the person has not been told, of every queue of these outboxes; {}
    when none. Reading it says nothing to them, so it stays until a command in their terminal does."""
    lines = _to_recorded_lines((queue.dir for journal in journals for queue in journal.namespaces()), load_unsaid)
    return {"hidden_text": lines} if lines else {}


def _to_recorded_lines(journal_dirs: Iterable[Path], load: Callable[[Path], list[RecordedNotice]]) -> list[str]:
    found: list[RecordedNotice] = []
    for journal_dir in journal_dirs:
        try:
            found += load(journal_dir)
        except Exception:  # noqa: BLE001 -- a notice never breaks a command; the next one says it
            continue
    lines = []
    hidden = [f"{say_field(notice.field)}{_say_run(notice.run)}" for notice in found if notice.field is not None]
    if hidden:
        left = len(hidden) - MAX_SHOWN_FIELDS
        is_kept_once = any(_is_kept_once("", notice.field) for notice in found if notice.field is not None)
        lines.append(f"Probe hid text that looks like a key when it sent queued writes: {'; '.join(hidden[:MAX_SHOWN_FIELDS])}"
                     f"{f'; and {left} more' if left > 0 else ''}. Not keys? Make the write again with "
                     f"{KEEP_SECRETS_FLAG} \"<why>\".{f' {_KEPT_ONCE_ADVICE}' if is_kept_once else ''}")
    unkept = {notice.can_keep for notice in found if notice.field is None}
    if False in unkept:
        lines.append(f"A queued write asked for {KEEP_SECRETS_FLAG}, which this Probe server does not know yet: it was "
                     "saved, with any text that looks like a key hidden.")
    if None in unkept:
        lines.append(f"A queued write asked for {KEEP_SECRETS_FLAG}, and Probe did not say if it can keep text. Read "
                     "it back to check.")
    return lines


def _warn_once(run: str, item: NoticeField) -> None:
    key = (run, item.path)
    with _LOCK:
        if key in _WARNED or len(_WARNED) >= _MAX_FIELDS:
            return
        _WARNED.add(key)
    safe_warn.warn(
        f"probe: hid text that looks like a key{_say_run(run)}: {say_field(item)}. Not a key? Start the job with "
        f"{KEEP_SECRETS_ENV}=\"<why>\", or pass keep_secrets=\"<why>\" to probe.init(). Said once per field."
    )


def warn_if_not_kept(client: Any, run: object) -> None:
    """A job that asked to keep ``run``'s text, on a server that does not know how: say so once, while it can still be
    stopped. Its writes go through either way. Never raises."""
    try:
        if _collected is not None or get_keep_reason(run) is None or ("", KEEP_SECRETS_FEATURE) in _WARNED:
            return
        can_keep = can_server_keep(client)
        if can_keep is not True:
            _warn_unkept(can_keep)
    except Exception:  # noqa: BLE001 -- a notice never stops a run
        return


def _warn_unkept(can_keep: bool | None) -> None:
    """Once per process: a run asked to keep its text, and the server cannot (False) or did not say (None)."""
    with _LOCK:
        if ("", KEEP_SECRETS_FEATURE) in _WARNED:
            return
        _WARNED.add(("", KEEP_SECRETS_FEATURE))
    asked = f"{KEEP_SECRETS_ENV} / keep_secrets="
    why = (f"this Probe server does not know {asked} yet: text that looks like a key will be hidden" if can_keep is False
           else f"Probe did not say if it knows {asked}: text that looks like a key may be hidden")
    safe_warn.warn(f"probe: {why}. The run is recorded either way.")


def can_server_keep_over(transport: Any) -> bool | None:
    """`can_server_keep`, asked over a transport: for code below the client."""
    from .. import errors

    try:
        listed = transport.get(SERVER_FEATURES)
    except errors.NotFoundError:
        return False  # a server from before the list
    except Exception:  # noqa: BLE001 -- a notice never fails a command
        return None
    return KEEP_SECRETS_FEATURE in ((listed or {}).get("features") or ())


def _is_kept_once(route: str, item: NoticeField) -> bool:
    """A value in a config (`/config/c_token`), a pane or a visual. The server leaves what a stored text
    already holds alone, but not these: their next save hides the value again."""
    return _CONFIG_PATH.search(item.path) is not None or _PANE_ROUTE.search(route) is not None


def say_field(item: NoticeField) -> str:
    """`/config/c_token (field-name)`, `/notes line 12 (github-token)`. A path is the sender's text: printable
    characters only."""
    path = "".join(char if char.isprintable() else "?" for char in item.path)
    if len(path) > MAX_SHOWN_PATH_CHARS:
        path = "…" + path[-MAX_SHOWN_PATH_CHARS:]
    line = f" line {item.line}" if item.line is not None else ""
    rules = ", ".join("not checked: the scan failed" if rule == SCAN_FAILED_RULE else rule for rule in item.rules)
    return f"{path or '/'}{line} ({rules or 'unnamed rule'})"


def _say_run(run: str) -> str:
    return f" in run {run}" if run else ""


def _say_fields(tally: _Tally) -> str:
    shown = [say_field(item) for item in list(tally.fields.values())[:MAX_SHOWN_FIELDS]]
    left = tally.count - len(shown)
    return "; ".join(shown) + (f"; and {left} more" if left > 0 and shown else "")


def _say_count(tally: _Tally) -> str:
    return "1 value that looks like a key" if tally.count == 1 else f"{tally.count:,} values that look like keys"
