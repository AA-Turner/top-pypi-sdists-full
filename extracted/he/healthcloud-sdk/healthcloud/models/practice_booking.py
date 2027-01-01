"""Models for joining a video call by appointment and for a practice owner's booking calls.

Written here, not generated: they describe responses the OpenAPI model generator has not produced yet.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import ApiModel


@dataclass
class AppointmentTelehealthTokenResponse(ApiModel):
    """The RTC token for one appointment's video call. The server chose the channel and the user id; join with these."""

    app_id: str
    channel_id: str
    uid: int
    rtc_token: str
    role: str
    ttl_seconds: int
    expires_at: str
    appointment_id: str


@dataclass
class PracticeSlotItem(ApiModel):
    slot_id: str
    start: str
    end: str


@dataclass
class PracticeSlotsOfPracticeResponse(ApiModel):
    practice_id: str | None = None
    practice_display: str | None = None
    timezone: str | None = None
    slot_minutes: int | None = None
    slots: list[PracticeSlotItem] = field(default_factory=list)


@dataclass
class OwnerBookedAppointmentResponse(ApiModel):
    appointment: dict[str, Any] = field(default_factory=dict)
