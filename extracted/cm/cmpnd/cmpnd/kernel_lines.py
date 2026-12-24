"""The kernel lines a deployment runs on: the DSPy minors the platform offers.

Each line, such as ``dspy-3.5``, names a DSPy minor, and a deployment on it always
runs that minor's newest patch. A deployment records its line when it is created,
and changing a program's line means deploying a new version
(``cmpnd deployments redeploy <version> --dspy 3.5``).

:func:`for_dspy` turns a minor such as ``3.5`` into the platform's line by asking
``GET /api/v1/kernel-lines``, and fails on a minor the platform does not offer or
offers only to versions that already run on it. :func:`report_chosen_line` prints the
line a deploy ran on and warns when it differs from the local DSPy.
:func:`check_deprecated_line` warns once per line when an answer names a deprecated
one in the ``X-Cmpnd-Kernel-Line-Deprecated`` header. ``_http.new_client`` installs
it on every client the SDK builds.
"""

from __future__ import annotations

import os
import re
import sys
import threading
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from cmpnd_ingest import caller_frame, process_local

ROUTE = "/api/v1/kernel-lines"

#: Names a deprecated line on an answer about a deployment on it, as
#: ``LINE; retires_on=DATE; move_to=LINE; move_to_dspy=MINOR``.
HEADER_DEPRECATED = "X-Cmpnd-Kernel-Line-Deprecated"

#: Set to "1" to silence the deprecation warning, as the SDK's other switches do.
SILENCE_ENV = "CMPND_NO_KERNEL_LINE_WARNING"

_MINOR = re.compile(r"^(\d+)\.(\d+)$")
_RELEASE = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?")


class KernelLineDeprecatedWarning(UserWarning):
    """A deployment runs on a kernel line that is deprecated and will stop running."""


class KernelLineNotOffered(LookupError):
    """The platform offers no line for the DSPy minor asked for, or none a new version may run on."""


@dataclass(frozen=True)
class KernelLine:
    """One kernel line as the platform lists it.

    ``id`` is what a deploy names, such as ``dspy-3.5``. ``dspy_minor`` is the minor
    it runs, and ``dspy_version`` the exact DSPy its kernel runs now. ``state`` is
    ``supported``, ``deprecated`` or ``retired``. ``selectable`` says whether a new
    version may run on it. ``default`` marks the line a fresh deploy uses when
    you omit the DSPy minor.
    """

    id: str
    dspy_minor: str
    state: str
    default: bool = False
    selectable: bool = False
    dspy_version: str | None = None
    deprecated_on: str | None = None
    retires_on: str | None = None
    retired_on: str | None = None

    @classmethod
    def from_listing(cls, item: dict[str, Any]) -> KernelLine:
        line_id = item.get("id")
        if not isinstance(line_id, str) or not line_id:
            raise ValueError(f"the platform listed a kernel line with no id: {sorted(item)}")
        state = str(item.get("state") or "")
        return cls(
            id=line_id,
            dspy_minor=str(item.get("dspy_minor") or line_id.removeprefix("dspy-")),
            state=state,
            default=bool(item.get("default")),
            # A serve that lists no `selectable` offers every supported line.
            selectable=bool(item["selectable"]) if "selectable" in item else state == "supported",
            dspy_version=item.get("dspy_version") or None,
            deprecated_on=item.get("deprecated_on"),
            retires_on=item.get("retires_on"),
            retired_on=item.get("retired_on"),
        )


def list_lines(transport: Any) -> list[KernelLine]:
    """Every line the platform lists, in its order. ``transport`` is a ``_http.ApiClient``."""
    return lines_from_listing(transport.get(ROUTE))


def lines_from_listing(answer: Any) -> list[KernelLine]:
    """The lines in a ``ROUTE`` answer, in its order."""
    items = answer.get("lines") if isinstance(answer, dict) else None
    return [KernelLine.from_listing(item) for item in items or [] if isinstance(item, dict)]


def parse_minor(value: str) -> str:
    """``value`` as a DSPy minor, ``MAJOR.MINOR``. A patch is refused: a line runs its minor's newest patch."""
    text = value.strip() if isinstance(value, str) else ""  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
    if _MINOR.match(text):
        return text
    if _RELEASE.match(text):
        major, minor = text.split(".")[:2]
        raise ValueError(
            f"--dspy takes a DSPy minor such as {major}.{minor}, not {text!r}: "
            f"the platform always runs a minor's newest patch"
        )
    raise ValueError(f"--dspy takes a DSPy minor such as 3.5 (got {value!r})")


def for_dspy(lines: list[KernelLine], minor: str) -> KernelLine:
    """The line a new version on DSPy ``minor`` runs on.

    Raises :class:`KernelLineNotOffered` naming the minors the platform offers when
    none matches, and the reason when the matching line takes no new versions.
    """
    wanted = parse_minor(minor)
    for line in lines:
        if line.dspy_minor == wanted:
            if line.selectable:
                return line
            raise KernelLineNotOffered(_not_selectable(line, lines))
    offered = ", ".join(line.dspy_minor for line in lines if line.selectable) or "none"
    raise KernelLineNotOffered(f"the platform offers no DSPy {wanted}; it offers {offered}")


def _not_selectable(line: KernelLine, lines: list[KernelLine]) -> str:
    to = next((other for other in lines if other.default), None)
    move = f"; deploy on DSPy {to.dspy_minor}" if to is not None else ""
    if line.state == "retired":
        on = f" on {line.retired_on}" if line.retired_on else ""
        return f"{line.id} (DSPy {line.dspy_minor}) was retired{on}{move}"
    if line.state == "deprecated":
        on = f" and retires on {line.retires_on}" if line.retires_on else ""
        return f"{line.id} (DSPy {line.dspy_minor}) is deprecated{on}, so new versions may not run on it{move}"
    return f"{line.id} (DSPy {line.dspy_minor}) needs a newer cmpnd server than this one runs"


def _release(value: str | None) -> tuple[int, int, int] | None:
    matched = _RELEASE.match(value or "")
    if matched is None:
        return None
    major, minor, patch = matched.groups()
    return int(major), int(minor), int(patch or 0)


def report_chosen_line(answer: Any, what: str, *, local_dspy: str | None) -> None:
    """Print the line a deploy's version runs on, and say when it differs from the local DSPy.

    ``answer`` is the deploy or redeploy answer. One line names the line, its DSPy and
    why the platform chose it. When the line's minor differs from ``local_dspy``, the
    line the program was written against, a second line says so, because the local
    import check ran another DSPy than the program will. A newer local DSPy than the
    line runs raises a ``RuntimeWarning``: the local check can pass on a spelling the
    line's DSPy rejects. A server that answers no line says nothing.
    """
    line = answer.get("kernel_line") if isinstance(answer, dict) else None
    if not isinstance(line, dict) or not line.get("id"):
        return
    line_dspy = line.get("dspy_version") or line.get("dspy_minor")
    label = f"{line['id']} (DSPy {line_dspy})" if line_dspy else str(line["id"])
    reason = line.get("reason")
    print(f"{what}: kernel line {label}" + (f": {reason}" if reason else ""), file=sys.stderr)
    local = _release(local_dspy)
    running = _release(line.get("dspy_version")) or _release(line.get("dspy_minor"))
    if local is None or running is None or local[:2] == running[:2]:
        return
    print(
        f"{what}: your local DSPy is {local_dspy}, and this version runs DSPy {line_dspy}. "
        f"Deploy with --dspy {local[0]}.{local[1]} to run your local minor.",
        file=sys.stderr,
    )
    if local > running:
        warnings.warn(
            f"local DSPy {local_dspy} is newer than the DSPy {line_dspy} this version runs on {line['id']}. "
            "The local import check can pass even when the older DSPy rejects a newer spelling.",
            RuntimeWarning,
            stacklevel=3,
        )


_warned: set[str] = set()


def _lock() -> threading.Lock:
    """This process's lock for the warned set.

    Built by the process that takes it (see ``process_local``), so a lock another
    thread held when this process was forked never blocks it.
    """
    return process_local.lock("kernel_lines")


def _parse_header(value: str) -> dict[str, str]:
    parts = [part.strip() for part in value.split(";")]
    out = {"line": parts[0]} if parts and parts[0] else {}
    for part in parts[1:]:
        key, sep, val = part.partition("=")
        if sep:
            out[key.strip()] = val.strip()
    return out


def deprecation_message(fields: dict[str, str]) -> str:
    """The warning a deprecated line's header reads as."""
    line = fields.get("line", "this kernel line")
    when = f"retires on {fields['retires_on']}" if fields.get("retires_on") else "will retire"
    move_to = fields.get("move_to") or "a supported line"
    minor = fields.get("move_to_dspy")
    how = f"`cmpnd deployments redeploy <version> --dspy {minor}`" if minor else "`cmpnd deployments redeploy`"
    return (
        f"kernel line {line} is deprecated and {when}; versions on it stop running then. "
        f"Redeploy on {move_to} with {how}, then move your tag to the new version "
        f"(or set {SILENCE_ENV}=1 to silence this warning)."
    )


def check_deprecated_line(response: httpx.Response) -> None:
    """Warn once per process for each deprecated line an answer names."""
    value = response.headers.get(HEADER_DEPRECATED)
    if not value or os.environ.get(SILENCE_ENV) == "1":
        return
    fields = _parse_header(value)
    line = fields.get("line")
    if not line:
        return
    with _lock():
        if line in _warned:
            return
        _warned.add(line)
    warnings.warn(deprecation_message(fields), KernelLineDeprecatedWarning, stacklevel=caller_frame.stacklevel())


def event_hooks() -> dict[str, list[Callable[[httpx.Response], None]]]:
    """The ``event_hooks`` argument that installs the deprecation check on an httpx client."""
    return {"response": [check_deprecated_line]}
