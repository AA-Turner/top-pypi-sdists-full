"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class CalAttendee(ApiModel):
    name: Optional[str] = None
    email: Optional[str] = None
    time_zone: Optional[str] = None
    phone_number: Optional[str] = None
    language: Optional[str] = None

@dataclass
class CalBookingLocation(ApiModel):
    type: Optional[str] = None
    address: Optional[str] = None

@dataclass
class CalCreateBookingRequest(ApiModel):
    start: Optional[JsonValue] = None
    length_in_minutes: int = 0
    event_type_id: int = 0
    attendee: Optional[CalAttendee] = None
    guests: Optional[list[str]] = None
    meeting_url: Optional[str] = None
    location: Optional[CalBookingLocation] = None
    metadata: Optional[dict[str, JsonValue]] = None
    booking_fields_responses: Optional[dict[str, JsonValue]] = None
    instant: Optional[bool] = None

@dataclass
class CalHost(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None
    email: Optional[str] = None
    username: Optional[str] = None
    time_zone: Optional[str] = None

@dataclass
class CalEventTypeRef(ApiModel):
    id: Optional[int] = None
    slug: Optional[str] = None

@dataclass
class CalLocationResponse(ApiModel):
    value: Optional[str] = None
    option_value: Optional[str] = None

@dataclass
class CalBookingFieldsResponses(ApiModel):
    email: Optional[str] = None
    name: Optional[str] = None
    guests: Optional[list[str]] = None
    location: Optional[CalLocationResponse] = None

@dataclass
class CalBookingData(ApiModel):
    id: Optional[int] = None
    uid: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    hosts: Optional[list[CalHost]] = None
    status: Optional[str] = None
    cancellation_reason: Optional[str] = None
    cancelled_by_email: Optional[str] = None
    rescheduling_reason: Optional[str] = None
    rescheduled_by_email: Optional[str] = None
    rescheduled_from_uid: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    duration: Optional[int] = None
    event_type_id: Optional[int] = None
    event_type: Optional[CalEventTypeRef] = None
    meeting_url: Optional[str] = None
    location: Optional[str] = None
    absent_host: Optional[bool] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    metadata: Optional[dict[str, JsonValue]] = None
    rating: Optional[int] = None
    attendees: Optional[list[CalAttendee]] = None
    guests: Optional[list[str]] = None
    booking_fields_responses: Optional[CalBookingFieldsResponses] = None

@dataclass
class CalEventDetails(ApiModel):
    id: Optional[int] = None
    length_in_minutes: Optional[int] = None
    length_in_minutes_options: Optional[list[int]] = None
    title: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    locations: Optional[list[JsonValue]] = None
    booking_fields: Optional[list[JsonValue]] = None
    disable_guests: Optional[bool] = None
    slot_interval: Optional[int] = None
    minimum_booking_notice: Optional[int] = None
    before_event_buffer: Optional[int] = None
    after_event_buffer: Optional[int] = None
    recurrence: Optional[JsonValue] = None
    metadata: Optional[dict[str, JsonValue]] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    lock_time_zone_toggle_on_booking_page: Optional[bool] = None
    seats_per_time_slot: Optional[JsonValue] = None
    forward_params_success_redirect: Optional[JsonValue] = None
    success_redirect_url: Optional[JsonValue] = None
    is_instant_event: Optional[bool] = None
    seats_show_availability_count: Optional[bool] = None
    schedule_id: Optional[int] = None
    booking_limits_count: Optional[JsonValue] = None
    only_show_first_available_slot: Optional[bool] = None
    booking_limits_duration: Optional[JsonValue] = None
    booking_window: Optional[list[JsonValue]] = None
    booker_layouts: Optional[JsonValue] = None
    confirmation_policy: Optional[JsonValue] = None
    requires_booker_email_verification: Optional[bool] = None
    hide_calendar_notes: Optional[bool] = None
    color: Optional[JsonValue] = None
    seats: Optional[JsonValue] = None
    offset_start: Optional[int] = None
    custom_name: Optional[str] = None
    destination_calendar: Optional[JsonValue] = None
    use_destination_calendar_email: Optional[bool] = None
    hide_calendar_event_details: Optional[bool] = None
    owner_id: Optional[int] = None
    users: Optional[list[JsonValue]] = None

@dataclass
class CalSlot(ApiModel):
    start: Optional[str] = None

@dataclass
class CalAvailableSlotsResponse(ApiModel):
    status: Optional[str] = None
    data: Optional[dict[str, list[CalSlot]]] = None

@dataclass
class CalAvailabilityRule(ApiModel):
    days: Optional[list[str]] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    date: Optional[str] = None

@dataclass
class CalSchedule(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None
    time_zone: Optional[str] = None
    availability: Optional[list[CalAvailabilityRule]] = None
    is_default: Optional[bool] = None

@dataclass
class CalSyncResult(ApiModel):
    success: bool = False
    athena_slots: int = 0
    athena_telehealth_slots: int = 0
    cal_slots_before_update: int = 0
    cal_slots_after_update: int = 0
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    error: Optional[str] = None
    sync_datetime: Optional[str] = None
