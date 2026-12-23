"""SecretScanner: how the code snapshot asks which credential rules fire in a text (rule names, never values).
Picked once by scan depth; moves to sdk/redaction/ with redaction.py (a sync source the server vendors by path)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Protocol

from ....foundation.compat.compat import StrEnum
from ....foundation.transcripts.credential_scan import (
    _character_classes,
    decode_escapes as _decode_escapes,
    is_token_shaped as _is_token_shaped,
)
from ....foundation.transcripts.credential_scan.credential_scan import Finding
from .scanners.patterns import PatternScanner
from .scanners.quick import QuickScanner
from .scanners.vendor import VendorScanner


class SecretScanner(Protocol):
    """Finds credentials in text: each finding names a rule and a span, never the matched value."""

    def scan(self, text: str) -> list[Finding]:
        """Every credential-shaped span in `text`, in order."""
        ...


class ScanDepth(StrEnum):
    """How much of the shared rule set a scan runs."""

    FULL = "full"  # every rule, with the decoding layer (base64, %xx, \uXXXX)
    QUICK = "quick"  # every rule near its keywords, no decoding: for text past FULL_SCAN_MAX_BYTES
    VENDOR = "vendor"  # only the vendor-shaped rules, no decoding: output files (T51)


_SCANNERS: dict[ScanDepth, SecretScanner] = {
    ScanDepth.FULL: PatternScanner(), ScanDepth.QUICK: QuickScanner(), ScanDepth.VENDOR: VendorScanner(),
}


def get_scanner(depth: ScanDepth) -> SecretScanner:
    """The one scanner for `depth`."""
    return _SCANNERS[depth]


def count_character_classes(value: str) -> int:
    """How many of lowercase, uppercase and digits ``value`` uses: the shared rules' test for machine-made keys."""
    return _character_classes(value)


def is_token_shaped(value: str) -> bool:
    """Whether ``value`` could be, or hold, a machine-made token (the shared rules' test)."""
    return _is_token_shaped(value)


def decode_escapes(text: str) -> str:
    """``text`` with the escapes the shared rules decode (`\\x3d`, `\\u002b`, `%2B`) read as their characters."""
    return _decode_escapes(text)


def get_rules_folder() -> Path:
    """The shared rules' source folder: what a scan verdict depends on (`scanners.verdicts`)."""
    return Path(sys.modules[Finding.__module__].__file__).parent
