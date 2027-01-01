"""Mantle-owned types for the timer store public surface."""

from __future__ import annotations

from typing import Any, Callable, Coroutine, Mapping, Optional

from pydantic import BaseModel, ConfigDict, Field

# Type alias for timer callback functions
# (sender_id, session_id, optional scheduled_time)
TimerCallback = Callable[
    [str, Optional[str], Optional[float]], Coroutine[Any, Any, None]
]


class TimerStoreSettings(BaseModel):
    """Connection settings for a Mantle timer store.

    Custom stores and builtins read connection keys from ``params``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    params: Mapping[str, Any] = Field(default_factory=dict)


class SessionTimer(BaseModel):
    """Represents a scheduled session timer.

    Attributes:
        sender_id: The conversation ID this timer is associated with.
        session_id: The session ID when the timer was scheduled (for validation).
        scheduled_time: Unix timestamp when the timer should fire.
        metadata: Optional metadata associated with the timer.
    """

    sender_id: str
    session_id: Optional[str] = None
    scheduled_time: float
    metadata: dict[str, Any] = Field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """Serialize timer to dictionary."""
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SessionTimer:
        """Create SessionTimer from dictionary."""
        return cls.model_validate(data)

    @classmethod
    def create_timer(
        cls,
        sender_id: str,
        session_id: Optional[str],
        scheduled_time: float,
        metadata: Optional[dict[str, Any]] = None,
    ) -> SessionTimer:
        """Build a SessionTimer from store_timer arguments (shared by all stores)."""
        return cls(
            sender_id=sender_id,
            session_id=session_id,
            scheduled_time=scheduled_time,
            metadata=metadata or {},
        )


__all__ = ["SessionTimer", "TimerCallback", "TimerStoreSettings"]
