from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    ZocdocBookAndConfirmAppointmentRequest,
    ZocdocCancelAppointmentRequest,
    ZocdocConfirmAppointmentRequest,
    ZocdocCreateAppointmentAttachmentRequest,
    ZocdocCreateAppointmentRequest,
    ZocdocGetAppointmentByIdRequest,
    ZocdocGetAppointmentParticipantsRequest,
    ZocdocGetDirectoryNpisRequest,
    ZocdocGetFacilityByIdRequest,
    ZocdocGetInsurancePlanByIdRequest,
    ZocdocGetInsurancePlansRequest,
    ZocdocGetMultipleLocationsAvailabilityRequest,
    ZocdocGetProviderByNpiRequest,
    ZocdocGetProviderCalendarTimeslotsRequest,
    ZocdocGetProviderLocationByIdRequest,
    ZocdocGetProviderLocationInsuranceMappingsRequest,
    ZocdocGetProvidersByNpisRequest,
    ZocdocGetSchedulableEntitiesRequest,
    ZocdocListAppointmentsRequest,
    ZocdocRescheduleAppointmentRequest,
    ZocdocSearchFacilitiesRequest,
    ZocdocSearchProviderLocationsRequest,
    ZocdocSetProviderCalendarTimeslotsRequest,
    ZocdocUpdateAppointmentStatusRequest,
    ZocdocUpdateProviderLocationInsuranceMappingsRequest,
)
from .models import (
    ZocdocBookAndConfirmAppointmentResponse,
    ZocdocCancelAppointmentResponse,
    ZocdocConfirmAppointmentResponse,
    ZocdocCreateAppointmentAttachmentResponse,
    ZocdocCreateAppointmentResponse,
    ZocdocGetAppointmentByIdResponse,
    ZocdocGetAppointmentParticipantsResponse,
    ZocdocGetDirectoryNpisResponse,
    ZocdocGetFacilityByIdResponse,
    ZocdocGetInsurancePlanByIdResponse,
    ZocdocGetInsurancePlansResponse,
    ZocdocGetMultipleLocationsAvailabilityResponse,
    ZocdocGetProviderByNpiResponse,
    ZocdocGetProviderCalendarTimeslotsResponse,
    ZocdocGetProviderLocationByIdResponse,
    ZocdocGetProviderLocationInsuranceMappingsResponse,
    ZocdocGetProvidersByNpisResponse,
    ZocdocGetSchedulableEntitiesResponse,
    ZocdocListAppointmentsResponse,
    ZocdocRescheduleAppointmentResponse,
    ZocdocSearchFacilitiesResponse,
    ZocdocSearchProviderLocationsResponse,
    ZocdocSetProviderCalendarTimeslotsResponse,
    ZocdocUpdateAppointmentStatusResponse,
    ZocdocUpdateProviderLocationInsuranceMappingsResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "zocdoc"


class ZocdocClient(ConnectorClient):
    """SDK client for the Zocdoc connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("zocdoc", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def get_directory_npis(self, request: ZocdocGetDirectoryNpisRequest) -> ZocdocGetDirectoryNpisResponse:
        directory_id = request.directory_id
        body = self._merge(self._creds, {"directory_id": directory_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-directory-npis"), body)
        return ZocdocGetDirectoryNpisResponse.from_dict(raw)

    def get_providers_by_npis(self, request: ZocdocGetProvidersByNpisRequest) -> ZocdocGetProvidersByNpisResponse:
        npis = request.npis
        insurance_plan_id = request.insurance_plan_id
        body = self._merge(self._creds, {"npis": npis, "insurance_plan_id": insurance_plan_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-providers-by-npis"), body)
        return ZocdocGetProvidersByNpisResponse.from_dict(raw)

    def get_provider_by_npi(self, request: ZocdocGetProviderByNpiRequest) -> ZocdocGetProviderByNpiResponse:
        npi = request.npi
        insurance_plan_id = request.insurance_plan_id
        body = self._merge(self._creds, {"npi": npi, "insurance_plan_id": insurance_plan_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-provider-by-npi"), body)
        return ZocdocGetProviderByNpiResponse.from_dict(raw)

    def search_provider_locations(
        self, request: ZocdocSearchProviderLocationsRequest
    ) -> ZocdocSearchProviderLocationsResponse:
        zip_code = request.zip_code
        specialty_id = request.specialty_id
        visit_reason_id = request.visit_reason_id
        insurance_plan_id = request.insurance_plan_id
        visit_type = request.visit_type
        max_distance_miles = request.max_distance_miles
        page = request.page
        page_size = request.page_size
        body = self._merge(
            self._creds,
            {
                "zip_code": zip_code,
                "specialty_id": specialty_id,
                "visit_reason_id": visit_reason_id,
                "insurance_plan_id": insurance_plan_id,
                "visit_type": visit_type,
                "max_distance_miles": max_distance_miles,
                "page": page,
                "page_size": page_size,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-provider-locations"), body)
        return ZocdocSearchProviderLocationsResponse.from_dict(raw)

    def get_provider_location_by_id(
        self, request: ZocdocGetProviderLocationByIdRequest
    ) -> ZocdocGetProviderLocationByIdResponse:
        provider_location_id = request.provider_location_id
        insurance_plan_id = request.insurance_plan_id
        body = self._merge(
            self._creds, {"provider_location_id": provider_location_id, "insurance_plan_id": insurance_plan_id}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-provider-location-by-id"), body)
        return ZocdocGetProviderLocationByIdResponse.from_dict(raw)

    def get_multiple_locations_availability(
        self, request: ZocdocGetMultipleLocationsAvailabilityRequest
    ) -> ZocdocGetMultipleLocationsAvailabilityResponse:
        provider_location_ids = request.provider_location_ids
        visit_reason_id = request.visit_reason_id
        patient_type = request.patient_type
        start_date = request.start_date
        end_date = request.end_date
        body = self._merge(
            self._creds,
            {
                "provider_location_ids": provider_location_ids,
                "visit_reason_id": visit_reason_id,
                "patient_type": patient_type,
                "start_date": start_date,
                "end_date": end_date,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-multiple-locations-availability"), body)
        return ZocdocGetMultipleLocationsAvailabilityResponse.from_dict(raw)

    def create_appointment(self, request: ZocdocCreateAppointmentRequest) -> ZocdocCreateAppointmentResponse:
        appointment_data = request.appointment_data
        appointment_type = request.appointment_type
        body = self._merge(self._creds, {"appointment_data": appointment_data, "appointment_type": appointment_type})
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment"), body)
        return ZocdocCreateAppointmentResponse.from_dict(raw)

    def list_appointments(self, request: ZocdocListAppointmentsRequest) -> ZocdocListAppointmentsResponse:
        page = request.page
        page_size = request.page_size
        statuses = request.statuses
        developer_patient_id = request.developer_patient_id
        sort_by = request.sort_by
        sort_direction = request.sort_direction
        provider_ids = request.provider_ids
        location_ids = request.location_ids
        practice_ids = request.practice_ids
        start_time_utc_min = request.start_time_utc_min
        start_time_utc_max = request.start_time_utc_max
        created_time_utc_min = request.created_time_utc_min
        created_time_utc_max = request.created_time_utc_max
        last_modified_time_utc_min = request.last_modified_time_utc_min
        last_modified_time_utc_max = request.last_modified_time_utc_max
        body = self._merge(
            self._creds,
            {
                "page": page,
                "page_size": page_size,
                "statuses": statuses,
                "developer_patient_id": developer_patient_id,
                "sort_by": sort_by,
                "sort_direction": sort_direction,
                "provider_ids": provider_ids,
                "location_ids": location_ids,
                "practice_ids": practice_ids,
                "start_time_utc_min": start_time_utc_min,
                "start_time_utc_max": start_time_utc_max,
                "created_time_utc_min": created_time_utc_min,
                "created_time_utc_max": created_time_utc_max,
                "last_modified_time_utc_min": last_modified_time_utc_min,
                "last_modified_time_utc_max": last_modified_time_utc_max,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-appointments"), body)
        return ZocdocListAppointmentsResponse.from_dict(raw)

    def get_appointment_by_id(self, request: ZocdocGetAppointmentByIdRequest) -> ZocdocGetAppointmentByIdResponse:
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-by-id"), body)
        return ZocdocGetAppointmentByIdResponse.from_dict(raw)

    def confirm_appointment(self, request: ZocdocConfirmAppointmentRequest) -> ZocdocConfirmAppointmentResponse:
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "confirm-appointment"), body)
        return ZocdocConfirmAppointmentResponse.from_dict(raw)

    def reschedule_appointment(
        self, request: ZocdocRescheduleAppointmentRequest
    ) -> ZocdocRescheduleAppointmentResponse:
        appointment_id = request.appointment_id
        new_start_time = request.new_start_time
        body = self._merge(self._creds, {"appointment_id": appointment_id, "new_start_time": new_start_time})
        raw = self._post_raw(self._make_path(_SLUG, "reschedule-appointment"), body)
        return ZocdocRescheduleAppointmentResponse.from_dict(raw)

    def cancel_appointment(self, request: ZocdocCancelAppointmentRequest) -> ZocdocCancelAppointmentResponse:
        appointment_id = request.appointment_id
        cancellation_reason_type = request.cancellation_reason_type
        cancellation_reason = request.cancellation_reason
        body = self._merge(
            self._creds,
            {
                "appointment_id": appointment_id,
                "cancellation_reason_type": cancellation_reason_type,
                "cancellation_reason": cancellation_reason,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "cancel-appointment"), body)
        return ZocdocCancelAppointmentResponse.from_dict(raw)

    def get_appointment_participants(
        self, request: ZocdocGetAppointmentParticipantsRequest
    ) -> ZocdocGetAppointmentParticipantsResponse:
        appointment_id = request.appointment_id
        body = self._merge(self._creds, {"appointment_id": appointment_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-appointment-participants"), body)
        return ZocdocGetAppointmentParticipantsResponse.from_dict(raw)

    def update_appointment_status(
        self, request: ZocdocUpdateAppointmentStatusRequest
    ) -> ZocdocUpdateAppointmentStatusResponse:
        appointment_id = request.appointment_id
        appointment_status = request.appointment_status
        body = self._merge(self._creds, {"appointment_id": appointment_id, "appointment_status": appointment_status})
        raw = self._post_raw(self._make_path(_SLUG, "update-appointment-status"), body)
        return ZocdocUpdateAppointmentStatusResponse.from_dict(raw)

    def create_appointment_attachment(
        self, request: ZocdocCreateAppointmentAttachmentRequest
    ) -> ZocdocCreateAppointmentAttachmentResponse:
        appointment_id = request.appointment_id
        file_bytes = request.file_bytes
        file_name = request.file_name
        attachment_type = request.attachment_type
        body = self._merge(
            self._creds,
            {
                "appointment_id": appointment_id,
                "file_bytes": file_bytes,
                "file_name": file_name,
                "attachment_type": attachment_type,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-appointment-attachment"), body)
        return ZocdocCreateAppointmentAttachmentResponse.from_dict(raw)

    def book_and_confirm_appointment(
        self, request: ZocdocBookAndConfirmAppointmentRequest
    ) -> ZocdocBookAndConfirmAppointmentResponse:
        appointment_data = request.appointment_data
        appointment_type = request.appointment_type
        body = self._merge(self._creds, {"appointment_data": appointment_data, "appointment_type": appointment_type})
        raw = self._post_raw(self._make_path(_SLUG, "book-and-confirm-appointment"), body)
        return ZocdocBookAndConfirmAppointmentResponse.from_dict(raw)

    def get_insurance_plans(self, request: ZocdocGetInsurancePlansRequest) -> ZocdocGetInsurancePlansResponse:
        page = request.page
        page_size = request.page_size
        status = request.status
        state = request.state
        plan_type = request.plan_type
        program_type = request.program_type
        care_category = request.care_category
        body = self._merge(
            self._creds,
            {
                "page": page,
                "page_size": page_size,
                "status": status,
                "state": state,
                "plan_type": plan_type,
                "program_type": program_type,
                "care_category": care_category,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-plans"), body)
        return ZocdocGetInsurancePlansResponse.from_dict(raw)

    def get_insurance_plan_by_id(
        self, request: ZocdocGetInsurancePlanByIdRequest
    ) -> ZocdocGetInsurancePlanByIdResponse:
        insurance_plan_id = request.insurance_plan_id
        body = self._merge(self._creds, {"insurance_plan_id": insurance_plan_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-plan-by-id"), body)
        return ZocdocGetInsurancePlanByIdResponse.from_dict(raw)

    def get_provider_location_insurance_mappings(
        self, request: ZocdocGetProviderLocationInsuranceMappingsRequest
    ) -> ZocdocGetProviderLocationInsuranceMappingsResponse:
        provider_location_id = request.provider_location_id
        body = self._merge(self._creds, {"provider_location_id": provider_location_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-provider-location-insurance-mappings"), body)
        return ZocdocGetProviderLocationInsuranceMappingsResponse.from_dict(raw)

    def update_provider_location_insurance_mappings(
        self, request: ZocdocUpdateProviderLocationInsuranceMappingsRequest
    ) -> ZocdocUpdateProviderLocationInsuranceMappingsResponse:
        provider_location_id = request.provider_location_id
        insurance_plan_ids = request.insurance_plan_ids
        operation = request.operation
        body = self._merge(
            self._creds,
            {
                "provider_location_id": provider_location_id,
                "insurance_plan_ids": insurance_plan_ids,
                "operation": operation,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-provider-location-insurance-mappings"), body)
        return ZocdocUpdateProviderLocationInsuranceMappingsResponse.from_dict(raw)

    def get_schedulable_entities(
        self, request: ZocdocGetSchedulableEntitiesRequest
    ) -> ZocdocGetSchedulableEntitiesResponse:
        page = request.page
        page_size = request.page_size
        schedule_types = request.schedule_types
        recent_changes_72hrs = request.recent_changes_72hrs
        body = self._merge(
            self._creds,
            {
                "page": page,
                "page_size": page_size,
                "schedule_types": schedule_types,
                "recent_changes_72hrs": recent_changes_72hrs,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-schedulable-entities"), body)
        return ZocdocGetSchedulableEntitiesResponse.from_dict(raw)

    def search_facilities(self, request: ZocdocSearchFacilitiesRequest) -> ZocdocSearchFacilitiesResponse:
        zip_code = request.zip_code
        npis = request.npis
        building_type = request.building_type
        visit_reason_id = request.visit_reason_id
        insurance_plan_id = request.insurance_plan_id
        max_distance_miles = request.max_distance_miles
        page = request.page
        page_size = request.page_size
        body = self._merge(
            self._creds,
            {
                "zip_code": zip_code,
                "npis": npis,
                "building_type": building_type,
                "visit_reason_id": visit_reason_id,
                "insurance_plan_id": insurance_plan_id,
                "max_distance_miles": max_distance_miles,
                "page": page,
                "page_size": page_size,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "search-facilities"), body)
        return ZocdocSearchFacilitiesResponse.from_dict(raw)

    def get_facility_by_id(self, request: ZocdocGetFacilityByIdRequest) -> ZocdocGetFacilityByIdResponse:
        facility_id = request.facility_id
        body = self._merge(self._creds, {"facility_id": facility_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-facility-by-id"), body)
        return ZocdocGetFacilityByIdResponse.from_dict(raw)

    def get_provider_calendar_timeslots(
        self, request: ZocdocGetProviderCalendarTimeslotsRequest
    ) -> ZocdocGetProviderCalendarTimeslotsResponse:
        provider_id = request.provider_id
        date = request.date
        limit = request.limit
        next_page_token = request.next_page_token
        body = self._merge(
            self._creds, {"provider_id": provider_id, "date": date, "limit": limit, "next_page_token": next_page_token}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-provider-calendar-timeslots"), body)
        return ZocdocGetProviderCalendarTimeslotsResponse.from_dict(raw)

    def set_provider_calendar_timeslots(
        self, request: ZocdocSetProviderCalendarTimeslotsRequest
    ) -> ZocdocSetProviderCalendarTimeslotsResponse:
        provider_id = request.provider_id
        date = request.date
        timeslots = request.timeslots
        body = self._merge(self._creds, {"provider_id": provider_id, "date": date, "timeslots": timeslots})
        raw = self._post_raw(self._make_path(_SLUG, "set-provider-calendar-timeslots"), body)
        return ZocdocSetProviderCalendarTimeslotsResponse.from_dict(raw)
