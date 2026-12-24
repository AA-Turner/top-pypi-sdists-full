"""Why a file was held back, in plain words ("looks like a GitHub token, line 3"), never the value (D4, D14 rev 2).
The words are the contract's (`probe_contracts/hold_reasons.py`), so the server's alert says the same."""

from __future__ import annotations

from typing import Any

from probe.generated.hold_reasons import RULE_WORDS, describe_hold

from .vendor import VENDOR_RULE_NAMES

__all__ = ["RULE_WORDS", "describe_hold", "is_known_key_shape"]


def is_known_key_shape(skip: dict[str, Any]) -> bool:
    """A vendor's key shape or a key file's name: if the file is uploaded, the person should rotate it."""
    if skip.get("found_in") not in ("content", "scan_time", "path", "policy"):
        return True
    return any(str(rule) in VENDOR_RULE_NAMES for rule in skip.get("rules") or ())
