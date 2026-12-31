"""The heading over why a run that went quiet stopped, where a failed run's reads "Why it failed"."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ....generated.run_silence import ENDED_SILENCE_REASONS
from ....generated.run_status import get_shown_silence_reason

#: The key a quiet run's `failure` carries its heading under.
HEADING_FIELD = "heading"
#: Nothing says that a quiet run failed, or, for the second, that it ended.
_STOPPED_HEADING = "Why it stopped"
_NO_DATA_HEADING = "Why there is no data"


def add_quiet_heading(run: Mapping[str, Any], failure: dict | None) -> dict | None:
    """`failure` with the heading of a run that went quiet (`silence_reason`); as it came for one that failed."""
    reason = get_shown_silence_reason(str(run.get("status") or ""), run.get("silence_reason"))
    if failure is None or reason is None:
        return failure
    return {HEADING_FIELD: _STOPPED_HEADING if reason in ENDED_SILENCE_REASONS else _NO_DATA_HEADING, **failure}
