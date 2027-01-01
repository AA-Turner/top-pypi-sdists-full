"""What became of a description or intent a joining script offered its run (`RunPatch.text_if_absent`).

Standard library only."""

from __future__ import annotations

from ...compat import StrEnum


class RunTextOutcome(StrEnum):
    #: The run had none, and has the script's now.
    FILLED = "filled"
    #: The run already says the same.
    EQUAL = "equal"
    #: The run says something else, which stays.
    KEPT = "kept"
