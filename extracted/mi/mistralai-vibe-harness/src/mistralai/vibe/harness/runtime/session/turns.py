"""Typed outcomes and host policy for driving one Harness Turn."""

from dataclasses import dataclass
from typing import Protocol

from ...core import protocol as core_protocol


class TurnContinuationPolicy(Protocol):
    """Let a Host request control only at a Runtime-proven safe point."""

    def continuation_requested(self) -> bool: ...


class NeverRequestTurnContinuation:
    def continuation_requested(self) -> bool:
        return False


@dataclass(frozen=True, slots=True)
class TurnCompleted:
    output: list[core_protocol.ContentBlock]


@dataclass(frozen=True, slots=True)
class TurnFailed:
    error: core_protocol.ProtocolError


@dataclass(frozen=True, slots=True)
class TurnInterrupted:
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class TurnContinuationRequested:
    pass


type TurnRunResult = TurnCompleted | TurnFailed | TurnInterrupted | TurnContinuationRequested


__all__ = [
    "NeverRequestTurnContinuation",
    "TurnCompleted",
    "TurnContinuationPolicy",
    "TurnContinuationRequested",
    "TurnFailed",
    "TurnInterrupted",
    "TurnRunResult",
]
