"""Tell the user what the platform asks of them without refusing a call.

The server may answer a call and still ask its caller to do something, such as
accept Terms of Service that changed. It sends each such caller notice in an
``X-Cmpnd-Caller-Notice`` header on every answer, as one JSON object: ``notice``
(the message), ``notice_code`` (a stable code such as ``terms_not_accepted``),
the values the message names, and ``remedy``, the steps that clear it.
``docs/schemas/api-caller-notice.schema.json`` states the shape.

The check runs as an httpx response hook (:func:`event_hooks`) on every client
``cmpnd._http.new_client`` builds, and reports each notice once per process. The
library client raises a :class:`CallerNoticeWarning`. The ``cmpnd`` CLI reports
with :func:`print_to_stderr` instead, so a notice never reaches stdout and
``--json`` output stays one document, and it reports nothing during the commands
that clear a notice, such as ``cmpnd auth terms``. A notice never stops a call.
"""

from __future__ import annotations

import json
import sys
import threading
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

from cmpnd_ingest import caller_frame, process_local

from ._http import Remedy

HEADER = "X-Cmpnd-Caller-Notice"

#: The notice's own fields. Every other field is a value its message names.
_RESERVED = frozenset({"notice", "notice_code", "remedy"})


class CallerNoticeWarning(UserWarning):
    """The platform asks something of you, such as accepting changed Terms of Service."""


@dataclass(frozen=True)
class CallerNotice:
    """One thing the platform asks of the caller, with the steps that clear it."""

    code: str
    message: str
    remedy: Remedy | None = None
    values: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_json(cls, raw: object) -> CallerNotice | None:
        """The notice in one header value or list item, or None when it is not one."""
        if not isinstance(raw, dict):
            return None
        code, message = raw.get("notice_code"), raw.get("notice")
        if not isinstance(code, str) or not code or not isinstance(message, str):
            return None
        values = {k: v for k, v in raw.items() if k not in _RESERVED}
        return cls(code=code, message=message, remedy=Remedy.from_body(raw), values=values)

    def lines(self) -> list[str]:
        """The notice as plain lines for a person: the message, then each step to take.

        A request step is for a caller of the HTTP API, and a CLI user takes the
        command step beside it, so the lines leave request steps out.
        """
        out = [self.message]
        for step in self.remedy.steps if self.remedy else ():
            if label := _STEP_LABELS.get(step.kind):
                if text := str(step):
                    out.append(f"  {label} {text}")
        return out


_STEP_LABELS = {"link": "Open:", "command": "Run: ", "code": "Add: "}


def from_response(response: httpx.Response) -> list[CallerNotice]:
    """Every caller notice an answer sends, in order, skipping any it cannot read."""
    notices: list[CallerNotice] = []
    for value in response.headers.get_list(HEADER):
        try:
            raw = json.loads(value)
        except ValueError:
            continue
        if notice := CallerNotice.from_json(raw):
            notices.append(notice)
    return notices


Reporter = Callable[[CallerNotice], None]


def warn(notice: CallerNotice) -> None:
    """Report a notice as a :class:`CallerNoticeWarning`, the library client's way."""
    warnings.warn("\n".join(notice.lines()), CallerNoticeWarning, stacklevel=caller_frame.stacklevel())


def print_to_stderr(notice: CallerNotice) -> None:
    """Report a notice as plain lines on stderr, the CLI's way."""
    sys.stderr.write("Notice: " + "\n".join(notice.lines()) + "\n")
    sys.stderr.flush()


_reporter: Reporter | None = warn
_reported: set[str] = set()


def _lock() -> threading.Lock:
    """This process's lock for the reported set (see ``process_local``)."""
    return process_local.lock("caller_notices")


def report_with(reporter: Reporter | None) -> None:
    """Report this process's notices with ``reporter``, or report none for None."""
    global _reporter
    _reporter = reporter


def check_caller_notices(response: httpx.Response) -> None:
    """Report each notice an answer sends, once per process and code."""
    if _reporter is None or HEADER not in response.headers:
        return
    for notice in from_response(response):
        with _lock():
            if notice.code in _reported:
                continue
            _reported.add(notice.code)
        _reporter(notice)


def event_hooks() -> dict[str, list[Callable[[httpx.Response], None]]]:
    """The ``event_hooks`` argument that installs the check on an httpx client."""
    return {"response": [check_caller_notices]}
