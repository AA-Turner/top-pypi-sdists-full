from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    CalAssignScheduleToEventTypeRequest,
    CalCreateBookingRequest,
    CalCreateScheduleRequest,
    CalGetAllBookingsRequest,
    CalGetAvailableSlotsRequest,
    CalGetScheduleByIdRequest,
    CalGetScheduleForEventTypeRequest,
    CalSyncWithAthenaRequest,
    CalUpdateAvailabilityFromAthenaSlotsRequest,
    CalUpdateScheduleRequest,
)
from .models import (
    CalAssignScheduleToEventTypeResponse,
    CalCreateBookingResponse,
    CalCreateScheduleResponse,
    CalGetAllBookingsResponse,
    CalGetAvailableSlotsResponse,
    CalGetEventTypesResponse,
    CalGetScheduleByIdResponse,
    CalGetScheduleForEventTypeResponse,
    CalSyncWithAthenaResponse,
    CalUpdateAvailabilityFromAthenaSlotsResponse,
    CalUpdateScheduleResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "cal"


class CalClient(ConnectorClient):
    """SDK client for the Cal connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("cal", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def get_all_bookings(self, request: CalGetAllBookingsRequest) -> CalGetAllBookingsResponse:
        attendee_email = request.attendee_email
        attendee_name = request.attendee_name
        after_start = request.after_start
        before_end = request.before_end
        body = self._merge(
            self._creds,
            {
                "attendee_email": attendee_email,
                "attendee_name": attendee_name,
                "after_start": after_start,
                "before_end": before_end,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-all-bookings"), body)
        return CalGetAllBookingsResponse.from_dict(raw)

    def create_booking(self, request: CalCreateBookingRequest) -> CalCreateBookingResponse:
        booking = request.booking
        body = self._merge(self._creds, {"booking": booking})
        raw = self._post_raw(self._make_path(_SLUG, "create-booking"), body)
        return CalCreateBookingResponse.from_dict(raw)

    def get_event_types(self) -> CalGetEventTypesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-event-types"), body)
        return CalGetEventTypesResponse.from_dict(raw)

    def get_available_slots(self, request: CalGetAvailableSlotsRequest) -> CalGetAvailableSlotsResponse:
        start_date = request.start_date
        end_date = request.end_date
        event_type_id = request.event_type_id
        body = self._merge(
            self._creds, {"start_date": start_date, "end_date": end_date, "event_type_id": event_type_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-available-slots"), body)
        return CalGetAvailableSlotsResponse.from_dict(raw)

    def get_schedule_for_event_type(
        self, request: CalGetScheduleForEventTypeRequest
    ) -> CalGetScheduleForEventTypeResponse:
        event_type_id = request.event_type_id
        body = self._merge(self._creds, {"event_type_id": event_type_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-schedule-for-event-type"), body)
        return CalGetScheduleForEventTypeResponse.from_dict(raw)

    def get_schedule_by_id(self, request: CalGetScheduleByIdRequest) -> CalGetScheduleByIdResponse:
        schedule_id = request.schedule_id
        body = self._merge(self._creds, {"schedule_id": schedule_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-schedule-by-id"), body)
        return CalGetScheduleByIdResponse.from_dict(raw)

    def create_schedule(self, request: CalCreateScheduleRequest) -> CalCreateScheduleResponse:
        name = request.name
        body = self._merge(self._creds, {"name": name})
        raw = self._post_raw(self._make_path(_SLUG, "create-schedule"), body)
        return CalCreateScheduleResponse.from_dict(raw)

    def assign_schedule_to_event_type(
        self, request: CalAssignScheduleToEventTypeRequest
    ) -> CalAssignScheduleToEventTypeResponse:
        event_type_id = request.event_type_id
        schedule_id = request.schedule_id
        body = self._merge(self._creds, {"event_type_id": event_type_id, "schedule_id": schedule_id})
        raw = self._post_raw(self._make_path(_SLUG, "assign-schedule-to-event-type"), body)
        return CalAssignScheduleToEventTypeResponse.from_dict(raw)

    def update_schedule(self, request: CalUpdateScheduleRequest) -> CalUpdateScheduleResponse:
        schedule_id = request.schedule_id
        availability_rules = request.availability_rules
        body = self._merge(self._creds, {"schedule_id": schedule_id, "availability_rules": availability_rules})
        raw = self._post_raw(self._make_path(_SLUG, "update-schedule"), body)
        return CalUpdateScheduleResponse.from_dict(raw)

    def update_availability_from_athena_slots(
        self, request: CalUpdateAvailabilityFromAthenaSlotsRequest
    ) -> CalUpdateAvailabilityFromAthenaSlotsResponse:
        athena_slots = request.athena_slots
        event_type_id = request.event_type_id
        body = self._merge(self._creds, {"athena_slots": athena_slots, "event_type_id": event_type_id})
        raw = self._post_raw(self._make_path(_SLUG, "update-availability-from-athena-slots"), body)
        return CalUpdateAvailabilityFromAthenaSlotsResponse.from_dict(raw)

    def sync_with_athena(self, request: CalSyncWithAthenaRequest) -> CalSyncWithAthenaResponse:
        athena_slots = request.athena_slots
        start_date = request.start_date
        end_date = request.end_date
        event_type_id = request.event_type_id
        body = self._merge(
            self._creds,
            {
                "athena_slots": athena_slots,
                "start_date": start_date,
                "end_date": end_date,
                "event_type_id": event_type_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "sync-with-athena"), body)
        return CalSyncWithAthenaResponse.from_dict(raw)
