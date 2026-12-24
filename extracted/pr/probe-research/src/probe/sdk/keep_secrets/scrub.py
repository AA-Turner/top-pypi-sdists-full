"""The client's own scrubs, all through one door: skipped when the write keeps its text, told when they hid something."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from .keep_secrets import get_job_reason, get_keep_reason
from .notices import is_command_running, note_hidden

Value = TypeVar("Value")


def scrub_unless_kept(
    value: Value,
    place: str,
    *,
    run: object = None,
    is_job: bool = False,
    scrub: Callable[[Value], Any] | None = None,
) -> Any:
    """``value`` through ``scrub`` (`redaction.default_scrub`), or as it is when ``run``'s writes keep their text.
    ``place``: what the notice calls it. ``is_job``: read before the job's run is open, so its environment counts (never
    in a `probe` command, `probe trial` included: its writes would not carry the reason)."""
    reads_environment = is_job and not is_command_running()
    if (get_job_reason() if reads_environment else get_keep_reason(run)) is not None:
        return value
    if scrub is None:
        from ..redaction import default_scrub

        scrub = default_scrub
    clean = scrub(value)
    if clean != value:
        note_hidden(place, run=run)
    return clean


def make_text_scrub(run: object, place: str) -> Callable[[str], str]:
    """`scrub_unless_kept` for each text of ``run`` called ``place``: only what looks like a key is replaced."""
    from ..redaction import scrub_string

    return lambda text: scrub_unless_kept(text, place, run=run, scrub=scrub_string)
