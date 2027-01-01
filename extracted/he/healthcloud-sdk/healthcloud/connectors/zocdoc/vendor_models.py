"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class ZocdocAddress(ApiModel):
    street: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

@dataclass
class ZocdocPatientAddress(ApiModel):
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None

@dataclass
class ZocdocLocationInfo(ApiModel):
    address1: Optional[str] = None
    address2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    distance_to_patient_mi: Optional[float] = None

@dataclass
class ZocdocSpecialty(ApiModel):
    specialty_id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None

@dataclass
class ZocdocVisitReason(ApiModel):
    visit_reason_id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None

@dataclass
class ZocdocProviderLocation(ApiModel):
    provider_location_id: Optional[str] = None
    provider_id: Optional[str] = None
    location_id: Optional[str] = None
    name: Optional[str] = None
    address: Optional[ZocdocAddress] = None
    phone: Optional[str] = None
    accepts_new_patients: Optional[bool] = None
    distance_miles: Optional[float] = None

@dataclass
class ZocdocProvider(ApiModel):
    provider_id: Optional[str] = None
    npi: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    title: Optional[str] = None
    gender_identity: Optional[str] = None
    languages: Optional[list[str]] = None
    specialties: Optional[list[ZocdocSpecialty]] = None
    visit_reasons: Optional[list[ZocdocVisitReason]] = None
    locations: Optional[list[ZocdocProviderLocation]] = None
    bio: Optional[str] = None
    profile_image_url: Optional[str] = None

@dataclass
class ZocdocProviderCredentials(ApiModel):
    certifications: Optional[list[str]] = None
    institutions: Optional[list[str]] = None

@dataclass
class ZocdocProviderInfo(ApiModel):
    npi: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    title: Optional[str] = None
    full_name: Optional[str] = None
    gender_identity: Optional[str] = None
    specialties: Optional[list[str]] = None
    specialty_ids: Optional[list[str]] = None
    default_visit_reason_id: Optional[str] = None
    visit_reason_ids: Optional[list[str]] = None
    statement: Optional[str] = None
    provider_photo_url: Optional[str] = None
    languages: Optional[list[str]] = None
    credentials: Optional[ZocdocProviderCredentials] = None

@dataclass
class ZocdocPracticeInfo(ApiModel):
    practice_id: Optional[str] = None
    practice_name: Optional[str] = None

@dataclass
class ZocdocBookingRequirements(ApiModel):
    required_fields: Optional[list[str]] = None
    accepts_booking_requests_from: Optional[list[str]] = None

@dataclass
class ZocdocProviderLocationResult(ApiModel):
    provider_location_id: Optional[str] = None
    provider_location_type: Optional[str] = None
    accepts_patient_insurance: Optional[str] = None
    first_availability_date: Optional[str] = None
    provider: Optional[ZocdocProviderInfo] = None
    location: Optional[ZocdocLocationInfo] = None
    practice: Optional[ZocdocPracticeInfo] = None
    booking_requirements: Optional[ZocdocBookingRequirements] = None

@dataclass
class ZocdocProviderLocationsPage(ApiModel):
    request_id: Optional[str] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
    total_count: Optional[int] = None
    next_url: Optional[str] = None
    provider_locations: Optional[list[ZocdocProviderLocationResult]] = None

@dataclass
class ZocdocAvailabilityTimeslot(ApiModel):
    start_time: Optional[str] = None
    visit_reason_id: Optional[str] = None
    booking_url: Optional[str] = None

@dataclass
class ZocdocFirstAvailability(ApiModel):
    start_time: Optional[str] = None
    visit_reason_id: Optional[str] = None
    booking_url: Optional[str] = None

@dataclass
class ZocdocProviderLocationAvailability(ApiModel):
    provider_location_id: Optional[str] = None
    first_availability: Optional[ZocdocFirstAvailability] = None
    timeslots: Optional[list[ZocdocAvailabilityTimeslot]] = None

@dataclass
class ZocdocAppointment(ApiModel):
    appointment_id: Optional[str] = None
    appointment_status: Optional[str] = None
    developer_patient_id: Optional[str] = None
    is_provider_resource: Optional[bool] = None
    location_phone_number: Optional[str] = None
    location_phone_extension: Optional[str] = None
    waiting_room_path: Optional[str] = None
    confirmation_type: Optional[str] = None
    start_time: Optional[str] = None
    created_time_utc: Optional[str] = None
    last_modified_time_utc: Optional[str] = None
    provider_location_id: Optional[str] = None
    practice_id: Optional[str] = None
    visit_reason_id: Optional[str] = None
    visit_type: Optional[str] = None
    patient_type: Optional[str] = None
    notes: Optional[str] = None
    cancellation_reason: Optional[str] = None
    cancellation_reason_type: Optional[str] = None

@dataclass
class ZocdocAppointmentsPage(ApiModel):
    request_id: Optional[str] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
    total_count: Optional[int] = None
    next_url: Optional[str] = None
    appointments: Optional[list[ZocdocAppointment]] = None

@dataclass
class ZocdocPatientInsurance(ApiModel):
    insurance_plan_id: Optional[str] = None
    insurance_group_number: Optional[str] = None
    insurance_member_id: Optional[str] = None
    is_self_pay: Optional[bool] = None

@dataclass
class ZocdocPatientUploadedAttachment(ApiModel):
    attachment_type: Optional[str] = None
    attachment_url: Optional[str] = None
    side: Optional[str] = None

@dataclass
class ZocdocParticipantPatient(ApiModel):
    patient_id: Optional[str] = None
    developer_patient_id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex_at_birth: Optional[str] = None
    phone_number: Optional[str] = None
    email_address: Optional[str] = None
    patient_address: Optional[ZocdocPatientAddress] = None
    insurance: Optional[ZocdocPatientInsurance] = None
    gender: Optional[list[str]] = None
    uploaded_attachments: Optional[list[ZocdocPatientUploadedAttachment]] = None
    is_booked_by_another_patient: Optional[bool] = None

@dataclass
class ZocdocAppointmentParticipants(ApiModel):
    patient: Optional[ZocdocParticipantPatient] = None
    provider_id: Optional[str] = None
    location_id: Optional[str] = None

@dataclass
class ZocdocAttachmentInfo(ApiModel):
    attachment_type: Optional[str] = None

@dataclass
class ZocdocAttachmentResult(ApiModel):
    appointment_id: Optional[str] = None
    attachments: Optional[list[ZocdocAttachmentInfo]] = None

@dataclass
class ZocdocInsuranceCarrier(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None

@dataclass
class ZocdocCoverageArea(ApiModel):
    is_national: Optional[bool] = None
    states: Optional[list[str]] = None

@dataclass
class ZocdocInsurancePlan(ApiModel):
    id: Optional[str] = None
    name: Optional[str] = None
    carrier: Optional[ZocdocInsuranceCarrier] = None
    plan_type: Optional[str] = None
    program_type: Optional[str] = None
    status: Optional[str] = None
    care_categories: Optional[list[str]] = None
    coverage_area: Optional[ZocdocCoverageArea] = None

@dataclass
class ZocdocInsurancePlansPage(ApiModel):
    request_id: Optional[str] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
    total_count: Optional[int] = None
    next_url: Optional[str] = None
    plans: Optional[list[ZocdocInsurancePlan]] = None

@dataclass
class ZocdocInsuranceCarrierNetwork(ApiModel):
    program_type: Optional[str] = None
    network_type: Optional[str] = None
    insurance_plan_ids: Optional[list[str]] = None

@dataclass
class ZocdocEligibleInsurance(ApiModel):
    insurance_carrier_id: Optional[str] = None
    insurance_carrier_networks: Optional[list[ZocdocInsuranceCarrierNetwork]] = None

@dataclass
class ZocdocInsuranceMappings(ApiModel):
    insurance_plan_mappings: Optional[list[dict]] = None
    eligible_insurances: Optional[list[ZocdocEligibleInsurance]] = None

@dataclass
class ZocdocPatientAvailabilitySummary(ApiModel):
    next_available_utc: Optional[str] = None
    next_28_days: Optional[str] = None
    url: Optional[str] = None

@dataclass
class ZocdocSchedulableEntity(ApiModel):
    id: Optional[str] = None
    npi: Optional[str] = None
    type: Optional[str] = None
    go_live_timestamp_utc: Optional[str] = None
    profile_last_modified_timestamp_utc: Optional[str] = None
    new_patient_availability: Optional[ZocdocPatientAvailabilitySummary] = None
    existing_patient_availability: Optional[ZocdocPatientAvailabilitySummary] = None

@dataclass
class ZocdocSchedulableEntitiesPage(ApiModel):
    request_id: Optional[str] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
    total_count: Optional[int] = None
    next_url: Optional[str] = None
    schedulable_entities: Optional[list[ZocdocSchedulableEntity]] = None
    recent_change_summary: Optional[dict] = None

@dataclass
class ZocdocFacilitySchedule(ApiModel):
    schedule_id: Optional[str] = None
    provider_location_id: Optional[str] = None
    booking_requirements: Optional[ZocdocBookingRequirements] = None

@dataclass
class ZocdocFacility(ApiModel):
    facility_id: Optional[str] = None
    name: Optional[str] = None
    npi: Optional[str] = None
    building_type: Optional[str] = None
    specialties: Optional[list[str]] = None
    languages: Optional[list[str]] = None
    visit_reason_ids: Optional[list[str]] = None
    default_visit_reason_id: Optional[str] = None
    location: Optional[ZocdocLocationInfo] = None
    schedule: Optional[ZocdocFacilitySchedule] = None
    practice: Optional[ZocdocPracticeInfo] = None

@dataclass
class ZocdocFacilitiesPage(ApiModel):
    request_id: Optional[str] = None
    page: Optional[int] = None
    page_size: Optional[int] = None
    total_count: Optional[int] = None
    next_url: Optional[str] = None
    facilities: Optional[list[ZocdocFacility]] = None

@dataclass
class ZocdocCalendarTimeslot(ApiModel):
    provider_id: Optional[str] = None
    location_id: Optional[str] = None
    start_time: Optional[str] = None
    time_zone: Optional[str] = None
    allowed_visit_reason_ids: Optional[list[str]] = None
    excluded_visit_reason_ids: Optional[list[str]] = None
    patient_type: Optional[str] = None

@dataclass
class ZocdocProviderTimeslots(ApiModel):
    request_id: Optional[str] = None
    next_page_token: Optional[str] = None
    timeslots: Optional[list[ZocdocCalendarTimeslot]] = None
