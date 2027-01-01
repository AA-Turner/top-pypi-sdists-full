"""Transfer requests and errors shared by output channels and tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


class TransferError(Exception):
    """A transfer could not be requested."""


class TransferNotSupported(TransferError):
    """The active output channel does not support transfers."""


@dataclass(frozen=True)
class TransferRequest:
    """Destination and optional context for one transfer request."""

    target: str | None = field(default=None, repr=False)
    context: Mapping[str, Any] | None = field(default=None, repr=False)
