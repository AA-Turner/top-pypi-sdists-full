"""Reusable argparse value parsers for the Agent Server CLI."""

from __future__ import annotations

import argparse
from pathlib import Path


def positive_float(value: str) -> float:
    """Parse a strictly positive floating-point value."""
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return parsed


def positive_int(value: str) -> int:
    """Parse a strictly positive integer value."""
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return parsed


def server_port(value: str) -> int:
    """Parse a TCP port that must bind to a concrete port number."""
    parsed = int(value)
    if not 1 <= parsed <= 65535:
        raise argparse.ArgumentTypeError("must be between 1 and 65535")
    return parsed


def optional_port(value: str) -> int:
    """Parse a TCP port, allowing zero for automatic allocation."""
    parsed = int(value)
    if not 0 <= parsed <= 65535:
        raise argparse.ArgumentTypeError("must be between 0 and 65535")
    return parsed


def absolute_path(value: str) -> Path:
    """Expand and normalize a CLI filesystem path."""
    return Path(value).expanduser().resolve()
