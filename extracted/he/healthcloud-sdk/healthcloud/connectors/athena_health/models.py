from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import AthenaAppointment as AthenaAppointmentPayload
from .vendor_models import AthenaAppointmentReason as AthenaAppointmentReasonPayload
from .vendor_models import AthenaCancerCase as AthenaCancerCasePayload
from .vendor_models import AthenaCareTeam as AthenaCareTeamPayload
from .vendor_models import AthenaClaim as AthenaClaimPayload
from .vendor_models import AthenaClinicalProvider as AthenaClinicalProviderPayload
from .vendor_models import AthenaDepartment as AthenaDepartmentPayload
from .vendor_models import AthenaEncounterDiagnosis as AthenaEncounterDiagnosisPayload
from .vendor_models import AthenaEncounterReasons as AthenaEncounterReasonsPayload
from .vendor_models import AthenaGpal as AthenaGpalPayload
from .vendor_models import AthenaGynHistory as AthenaGynHistoryPayload
from .vendor_models import AthenaHealthHistoryQuestion as AthenaHealthHistoryQuestionPayload
from .vendor_models import AthenaHpi as AthenaHpiPayload
from .vendor_models import AthenaInsurance as AthenaInsurancePayload
from .vendor_models import AthenaLabAnalyte as AthenaLabAnalytePayload
from .vendor_models import AthenaLabResult as AthenaLabResultPayload
from .vendor_models import AthenaPatient as AthenaPatientPayload
from .vendor_models import AthenaPerinatalHistory as AthenaPerinatalHistoryPayload
from .vendor_models import AthenaPortalAccess as AthenaPortalAccessPayload
from .vendor_models import AthenaProvider as AthenaProviderPayload
from .vendor_models import AthenaQuestionnaireScreener as AthenaQuestionnaireScreenerPayload
from .vendor_models import AthenaReviewOfSystems as AthenaReviewOfSystemsPayload
from .vendor_models import AthenaTelehealthDeeplink as AthenaTelehealthDeeplinkPayload


@dataclass
class AthenaHealthSearchPatientsRequest(ApiModel):
    first_name: str = ""
    last_name: str = ""
    dob: JsonValue = None
    gender: JsonValue = None
    home_phone: JsonValue = None
    mobile_phone: JsonValue = None
    ssn: JsonValue = None
    email: JsonValue = None
    limit: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSearchPatientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSearchPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetPatientRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPatientResponse(ConnectorResponse):
    data: AthenaPatientPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaPatientPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreatePatientRequest(ApiModel):
    first_name: JsonValue = None
    last_name: JsonValue = None
    date_of_birth: JsonValue = None
    sex_at_birth: JsonValue = None
    department_id: JsonValue = None
    email: JsonValue = None
    home_phone: JsonValue = None
    mobile_phone: JsonValue = None
    ssn: JsonValue = None
    street_address: JsonValue = None
    city: JsonValue = None
    state: JsonValue = None
    zip_code: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreatePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdatePatientRequest(ApiModel):
    patient_id: JsonValue = None
    extra: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdatePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthEnhancedBestMatchPatientsRequest(ApiModel):
    first_name: JsonValue = None
    last_name: JsonValue = None
    dob: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthEnhancedBestMatchPatientsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthEnhancedBestMatchPatientsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthEnhancedBestMatchPatientsByEmailRequest(ApiModel):
    email: JsonValue = None
    first_name: JsonValue = None
    last_name: JsonValue = None
    dob: str = ""
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthEnhancedBestMatchPatientsByEmailResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthEnhancedBestMatchPatientsByEmailResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListPatientsByCustomFieldRequest(ApiModel):
    custom_field_id: JsonValue = None
    custom_field_value: JsonValue = None
    limit: JsonValue = None
    offset: int = 0
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPatientsByCustomFieldResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPatientsByCustomFieldResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListPatientsRequest(ApiModel):
    first_name: JsonValue = None
    last_name: JsonValue = None
    dob: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPatientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListPatientsByDepartmentRequest(ApiModel):
    department_id: JsonValue = None
    limit: JsonValue = None
    max_pages: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPatientsByDepartmentResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPatientsByDepartmentResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListPatientsByLastUpdatedRangeRequest(ApiModel):
    start: JsonValue = None
    end: JsonValue = None
    department_id: JsonValue = None
    limit: JsonValue = None
    max_pages: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPatientsByLastUpdatedRangeResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPatientsByLastUpdatedRangeResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetGenderIdentityFieldsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetGenderIdentityFieldsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetGenderIdentityFieldsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPatientSearchTypesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPatientSearchTypesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPatientSearchTypesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPatientChangeEventsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPatientChangeEventsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPatientChangeEventsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPatientChangeSubscriptionRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPatientChangeSubscriptionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPatientChangeSubscriptionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListChangedPatientsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListChangedPatientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListChangedPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListRacesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListRacesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListRacesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListEthnicitiesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListEthnicitiesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListEthnicitiesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthSearchAllergensRequest(ApiModel):
    search_value: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSearchAllergensResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSearchAllergensResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListAllergyReactionsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListAllergyReactionsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListAllergyReactionsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListAllergiesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListAllergiesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListAllergiesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateAllergyRequest(ApiModel):
    patient_id: JsonValue = None
    allergen_id: JsonValue = None
    allergen_name: JsonValue = None
    onset_date: JsonValue = None
    reactions: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateAllergyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateAllergyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateAllergiesRequest(ApiModel):
    patient_id: JsonValue = None
    allergies: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateAllergiesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateAllergiesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSearchMedicationsRequest(ApiModel):
    search_value: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSearchMedicationsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSearchMedicationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListMedicationsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListMedicationsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListMedicationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateMedicationRequest(ApiModel):
    patient_id: JsonValue = None
    medication_id: JsonValue = None
    sig: JsonValue = None
    hidden: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateMedicationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateMedicationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateMedicationsSectionRequest(ApiModel):
    patient_id: JsonValue = None
    section_note: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateMedicationsSectionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateMedicationsSectionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateMedicationRequest(ApiModel):
    patient_id: JsonValue = None
    medication_entry_id: JsonValue = None
    start_date: JsonValue = None
    end_date: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateMedicationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateMedicationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeleteMedicationRequest(ApiModel):
    patient_id: JsonValue = None
    medication_entry_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteMedicationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteMedicationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetMedicationChangeEventsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetMedicationChangeEventsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetMedicationChangeEventsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSubscribeMedicationChangesRequest(ApiModel):
    event_name: JsonValue = None
    department_ids: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSubscribeMedicationChangesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSubscribeMedicationChangesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetMedicationChangeSubscriptionRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetMedicationChangeSubscriptionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetMedicationChangeSubscriptionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListMedicationChangesRequest(ApiModel):
    leave_unprocessed: JsonValue = None
    show_processed_start: JsonValue = None
    show_processed_end: JsonValue = None
    patient_ids: JsonValue = None
    limit: JsonValue = None
    offset: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListMedicationChangesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListMedicationChangesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthUnsubscribeMedicationChangesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUnsubscribeMedicationChangesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUnsubscribeMedicationChangesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListProblemsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListProblemsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListProblemsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateProblemRequest(ApiModel):
    patient_id: JsonValue = None
    snomed_code: JsonValue = None
    status: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateProblemResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateProblemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateProblemsSectionRequest(ApiModel):
    patient_id: JsonValue = None
    section_note: JsonValue = None
    replace_note: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateProblemsSectionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateProblemsSectionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetProblemChangeEventsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetProblemChangeEventsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetProblemChangeEventsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetProblemChangeSubscriptionRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetProblemChangeSubscriptionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetProblemChangeSubscriptionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListProblemChangesRequest(ApiModel):
    leave_unprocessed: JsonValue = None
    show_processed_start: JsonValue = None
    show_processed_end: JsonValue = None
    patient_ids: JsonValue = None
    limit: JsonValue = None
    offset: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListProblemChangesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListProblemChangesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListVitalsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListVitalsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListVitalsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateVitalRequest(ApiModel):
    patient_id: JsonValue = None
    readings: JsonValue = None
    source: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateVitalResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateVitalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListVitalsCcdaRequest(ApiModel):
    patient_id: JsonValue = None
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    limit: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListVitalsCcdaResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListVitalsCcdaResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthUpdateVitalRequest(ApiModel):
    patient_id: JsonValue = None
    vital_id: JsonValue = None
    value: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateVitalResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateVitalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetVitalsConfigurationRequest(ApiModel):
    show_unconfigured: JsonValue = None
    specialty_id: JsonValue = None
    limit: JsonValue = None
    offset: int = 0
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetVitalsConfigurationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetVitalsConfigurationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListLabResultsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListLabResultsResponse(ConnectorListResponse):
    items: list[AthenaLabResultPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaLabResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListLabResultsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetLabResultRequest(ApiModel):
    patient_id: JsonValue = None
    lab_result_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetLabResultResponse(ConnectorResponse):
    data: AthenaLabResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaLabResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetLabResultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListLabAnalytesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListLabAnalytesResponse(ConnectorListResponse):
    items: list[AthenaLabAnalytePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaLabAnalytePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListLabAnalytesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthAddLabResultDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    attachment_contents: JsonValue = None
    attachment_type: JsonValue = None
    accession_id: JsonValue = None
    codified_result_data: JsonValue = None
    tieto_order_id: JsonValue = None
    analytes: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthAddLabResultDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthAddLabResultDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListLabResultDocumentsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    limit: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListLabResultDocumentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListLabResultDocumentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetLabResultOriginalDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    lab_result_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetLabResultOriginalDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetLabResultOriginalDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListImmunizationsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListImmunizationsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListImmunizationsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateImmunizationRequest(ApiModel):
    patient_id: JsonValue = None
    cvx: JsonValue = None
    administer_date: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateImmunizationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateImmunizationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateVaccineRequest(ApiModel):
    patient_id: JsonValue = None
    vaccine_id: JsonValue = None
    administer_date: JsonValue = None
    cvx: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateVaccineResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateVaccineResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeleteVaccineRequest(ApiModel):
    patient_id: JsonValue = None
    vaccine_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteVaccineResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteVaccineResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListImmunizationsFhirRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListImmunizationsFhirResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListImmunizationsFhirResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListSocialHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    show_unanswered: bool = False
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListSocialHistoryResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListSocialHistoryResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateSocialHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    answers: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateSocialHistoryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateSocialHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetSocialHistoryTemplatesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetSocialHistoryTemplatesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetSocialHistoryTemplatesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListSocialHistoryQuestionsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListSocialHistoryQuestionsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListSocialHistoryQuestionsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListFamilyHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListFamilyHistoryResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListFamilyHistoryResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateFamilyHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    relation_key_id: JsonValue = None
    relation: JsonValue = None
    snomed_codes: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateFamilyHistoryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateFamilyHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListProceduresRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListProceduresResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListProceduresResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateProcedureRequest(ApiModel):
    patient_id: JsonValue = None
    procedure_code: JsonValue = None
    procedure_date: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateProcedureResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateProcedureResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListSurgicalHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListSurgicalHistoryResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListSurgicalHistoryResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListHealthHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListHealthHistoryResponse(ConnectorListResponse):
    items: list[AthenaHealthHistoryQuestionPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaHealthHistoryQuestionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListHealthHistoryResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthAnswerHealthQuestionRequest(ApiModel):
    patient_id: JsonValue = None
    question_id: JsonValue = None
    answer: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthAnswerHealthQuestionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthAnswerHealthQuestionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListMedicalHistoryQuestionsRequest(ApiModel):
    specialty: JsonValue = None
    patient_facing: JsonValue = None
    show_deleted: JsonValue = None
    limit: JsonValue = None
    offset: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListMedicalHistoryQuestionsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListMedicalHistoryQuestionsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListPrescriptionsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPrescriptionsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPrescriptionsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListReferralsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListReferralsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListReferralsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListCancerCasesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListCancerCasesResponse(ConnectorListResponse):
    items: list[AthenaCancerCasePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaCancerCasePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListCancerCasesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetCareTeamRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetCareTeamResponse(ConnectorResponse):
    data: AthenaCareTeamPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaCareTeamPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetCareTeamResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetRecipientClassesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetRecipientClassesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetRecipientClassesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetGpalRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetGpalResponse(ConnectorResponse):
    data: AthenaGpalPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaGpalPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetGpalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetGynHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetGynHistoryResponse(ConnectorResponse):
    data: AthenaGynHistoryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaGynHistoryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetGynHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetGynHistoryQuestionConfigurationRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetGynHistoryQuestionConfigurationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetGynHistoryQuestionConfigurationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPerinatalHistoryRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPerinatalHistoryResponse(ConnectorResponse):
    data: AthenaPerinatalHistoryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaPerinatalHistoryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPerinatalHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListPhysicalTherapyEpisodesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPhysicalTherapyEpisodesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPhysicalTherapyEpisodesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListInsuranceRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListInsuranceResponse(ConnectorListResponse):
    items: list[AthenaInsurancePayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaInsurancePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListInsuranceResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateInsuranceRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_package_id: JsonValue = None
    policy_holder_first_name: JsonValue = None
    policy_holder_last_name: JsonValue = None
    policy_holder_sex: JsonValue = None
    member_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateInsuranceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateInsuranceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreateInsurancePackageRequest(ApiModel):
    patient_id: JsonValue = None
    package_id: JsonValue = None
    first_name: JsonValue = None
    last_name: JsonValue = None
    sex: JsonValue = None
    insurance_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateInsurancePackageResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateInsurancePackageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeleteInsurancePackageRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteInsurancePackageResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteInsurancePackageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetInsurancePackagesRequest(ApiModel):
    member_id: JsonValue = None
    plan_name: JsonValue = None
    max_pages: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetInsurancePackagesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetInsurancePackagesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetTopInsurancePackagesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetTopInsurancePackagesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetTopInsurancePackagesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetEligibilityBenefitDetailsRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetEligibilityBenefitDetailsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetEligibilityBenefitDetailsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreateEligibilityBenefitDetailsRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateEligibilityBenefitDetailsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateEligibilityBenefitDetailsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUploadInsuranceCardRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    image_base64: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUploadInsuranceCardResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUploadInsuranceCardResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetInsuranceCardRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetInsuranceCardResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetInsuranceCardResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateInsuranceCardRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    image_base64: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateInsuranceCardResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateInsuranceCardResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeleteInsuranceCardRequest(ApiModel):
    patient_id: JsonValue = None
    insurance_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteInsuranceCardResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteInsuranceCardResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPrescriptionCardImageRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPrescriptionCardImageResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPrescriptionCardImageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUploadPrescriptionCardImageRequest(ApiModel):
    patient_id: JsonValue = None
    image_b64: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUploadPrescriptionCardImageResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUploadPrescriptionCardImageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListDocumentsRequest(ApiModel):
    patient_id: JsonValue = None
    document_subclass: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListDocumentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListDocumentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthUploadDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    file_bytes: JsonValue = None
    file_name: JsonValue = None
    document_subclass: JsonValue = None
    content_type: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUploadDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUploadDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetClinicalDocumentXmlRequest(ApiModel):
    patient_id: JsonValue = None
    document_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetClinicalDocumentXmlResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetClinicalDocumentXmlResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetDriversLicenseRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetDriversLicenseResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetDriversLicenseResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateDriversLicenseRequest(ApiModel):
    patient_id: JsonValue = None
    image_base64: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateDriversLicenseResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateDriversLicenseResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUploadImagingResultDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    fields: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUploadImagingResultDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUploadImagingResultDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListImagingResultDocumentsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    limit: JsonValue = None
    offset: int = 0
    extra: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListImagingResultDocumentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListImagingResultDocumentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetImagingResultDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    imaging_result_id: JsonValue = None
    include_pacs_link: bool = False
    show_template: bool = False
    get_entity_info: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetImagingResultDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetImagingResultDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetImagingResultOriginalDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    imaging_result_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetImagingResultOriginalDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetImagingResultOriginalDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeleteImagingResultDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    imaging_result_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteImagingResultDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteImagingResultDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPatientCcdaRequest(ApiModel):
    patient_id: JsonValue = None
    purpose: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPatientCcdaResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPatientCcdaResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdatePatientCcdaRequest(ApiModel):
    patient_id: JsonValue = None
    ccda: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdatePatientCcdaResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdatePatientCcdaResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthExportCertifiedCcdaRequest(ApiModel):
    patient_id: JsonValue = None
    document_type: JsonValue = None
    inpatient: bool = False
    version: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthExportCertifiedCcdaResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthExportCertifiedCcdaResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPatientPhotoRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPatientPhotoResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPatientPhotoResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUploadPatientPhotoRequest(ApiModel):
    patient_id: JsonValue = None
    file_bytes: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUploadPatientPhotoResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUploadPatientPhotoResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPortalAccessRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPortalAccessResponse(ConnectorResponse):
    data: AthenaPortalAccessPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaPortalAccessPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPortalAccessResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListConsentsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListConsentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListConsentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateConsentRequest(ApiModel):
    patient_id: JsonValue = None
    signature_name: JsonValue = None
    signature_datetime: JsonValue = None
    privacy_notice: bool = True
    patient_signature: bool = True
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateConsentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateConsentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetDefaultPharmacyRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetDefaultPharmacyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetDefaultPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSetDefaultPharmacyRequest(ApiModel):
    patient_id: JsonValue = None
    clinical_provider_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSetDefaultPharmacyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSetDefaultPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetPreferredPharmacyRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPreferredPharmacyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPreferredPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthAddPreferredPharmacyRequest(ApiModel):
    patient_id: JsonValue = None
    clinical_provider_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthAddPreferredPharmacyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthAddPreferredPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeletePreferredPharmacyRequest(ApiModel):
    patient_id: JsonValue = None
    clinical_provider_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeletePreferredPharmacyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeletePreferredPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSendSecureMessageRequest(ApiModel):
    patient_id: JsonValue = None
    subject: JsonValue = None
    text: JsonValue = None
    message_type: JsonValue = None
    provider_id: JsonValue = None
    department_id: JsonValue = None


@dataclass
class AthenaHealthSendSecureMessageResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSendSecureMessageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetAvailableMessageTypesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetAvailableMessageTypesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetAvailableMessageTypesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListSentMessagesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListSentMessagesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListSentMessagesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListInboxMessagesRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListInboxMessagesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListInboxMessagesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListAppointmentsRequest(ApiModel):
    date: JsonValue = None
    provider_id: JsonValue = None
    patient_id: JsonValue = None
    department_id: JsonValue = None


@dataclass
class AthenaHealthListAppointmentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListAppointmentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateAppointmentRequest(ApiModel):
    patient_id: JsonValue = None
    appointment_type_id: JsonValue = None
    appointment_time: JsonValue = None
    date: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateAppointmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetEncounterRequest(ApiModel):
    appointment_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetEncounterResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetEncounterResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCancelAppointmentRequest(ApiModel):
    appointment_id: JsonValue = None
    cancel_reason: JsonValue = None
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCancelAppointmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCancelAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthRetrieveAvailableAppointmentSlotsRequest(ApiModel):
    start_date: JsonValue = None
    end_date: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthRetrieveAvailableAppointmentSlotsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthRetrieveAvailableAppointmentSlotsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthBookAppointmentRequest(ApiModel):
    appointment_id: JsonValue = None
    patient_id: JsonValue = None
    appointment_type_id: JsonValue = None
    note: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthBookAppointmentResponse(ConnectorResponse):
    data: AthenaAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthBookAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetAppointmentDetailsRequest(ApiModel):
    appointment_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetAppointmentDetailsResponse(ConnectorResponse):
    data: AthenaAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetAppointmentDetailsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetBookedAppointmentsRequest(ApiModel):
    start_date: JsonValue = None
    end_date: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetBookedAppointmentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetBookedAppointmentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreateOpenAppointmentSlotRequest(ApiModel):
    appointment_date: JsonValue = None
    appointment_time: JsonValue = None
    appointment_type_id: JsonValue = None
    reason_id: JsonValue = None
    provider_id: JsonValue = None
    department_id: JsonValue = None


@dataclass
class AthenaHealthCreateOpenAppointmentSlotResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateOpenAppointmentSlotResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListPatientAppointmentsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPatientAppointmentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPatientAppointmentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateTelehealthDeeplinkRequest(ApiModel):
    patient_id: JsonValue = None
    appointment_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateTelehealthDeeplinkResponse(ConnectorResponse):
    data: AthenaTelehealthDeeplinkPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaTelehealthDeeplinkPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateTelehealthDeeplinkResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreateAppointmentNoteRequest(ApiModel):
    appointment_id: JsonValue = None
    note: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateAppointmentNoteResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateAppointmentNoteResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateAppointmentCustomFieldRequest(ApiModel):
    appointment_id: JsonValue = None
    name: JsonValue = None
    value: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateAppointmentCustomFieldResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateAppointmentCustomFieldResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListPatientAppointmentReasonsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListPatientAppointmentReasonsResponse(ConnectorListResponse):
    items: list[AthenaAppointmentReasonPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaAppointmentReasonPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListPatientAppointmentReasonsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListNewPatientAppointmentReasonsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListNewPatientAppointmentReasonsResponse(ConnectorListResponse):
    items: list[AthenaAppointmentReasonPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaAppointmentReasonPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListNewPatientAppointmentReasonsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListExistingPatientAppointmentReasonsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListExistingPatientAppointmentReasonsResponse(ConnectorListResponse):
    items: list[AthenaAppointmentReasonPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaAppointmentReasonPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListExistingPatientAppointmentReasonsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListAppointmentConfirmationStatusesRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListAppointmentConfirmationStatusesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListAppointmentConfirmationStatusesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListAppointmentTypesRequest(ApiModel):
    show_appointment_type_classes: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListAppointmentTypesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListAppointmentTypesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetAppointmentSlotSubscriptionRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetAppointmentSlotSubscriptionResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetAppointmentSlotSubscriptionResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSubscribeAppointmentSlotsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSubscribeAppointmentSlotsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSubscribeAppointmentSlotsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListEncountersForPatientRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListEncountersForPatientResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListEncountersForPatientResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetSoapNotesRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetSoapNotesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetSoapNotesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateSoapNoteRequest(ApiModel):
    encounter_id: JsonValue = None
    subjective: JsonValue = None
    objective: JsonValue = None
    assessment: JsonValue = None
    plan: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateSoapNoteResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateSoapNoteResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetAppointmentEncounterSummaryRequest(ApiModel):
    patient_id: JsonValue = None
    appointment_id: JsonValue = None
    skip_amendments: bool = False
    mobile: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetAppointmentEncounterSummaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetAppointmentEncounterSummaryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetEncounterSummaryRequest(ApiModel):
    encounter_id: JsonValue = None
    skip_amendments: bool = False
    mobile: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetEncounterSummaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetEncounterSummaryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetEncounterAssessmentRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetEncounterAssessmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetEncounterAssessmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateEncounterAssessmentRequest(ApiModel):
    encounter_id: JsonValue = None
    assessment_text: JsonValue = None
    replace_text: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateEncounterAssessmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateEncounterAssessmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreateLabOrderRequest(ApiModel):
    encounter_id: JsonValue = None
    diagnosis_snomed_code: JsonValue = None
    loinc: JsonValue = None
    provider_note: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateLabOrderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateLabOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSubmitOrderRequest(ApiModel):
    encounter_id: JsonValue = None
    order_id: JsonValue = None
    submit_via: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSubmitOrderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSubmitOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListEncounterOrdersRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListEncounterOrdersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListEncounterOrdersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListEncounterReasonsRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListEncounterReasonsResponse(ConnectorListResponse):
    items: list[AthenaEncounterReasonsPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaEncounterReasonsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListEncounterReasonsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthAddEncounterReasonRequest(ApiModel):
    encounter_id: JsonValue = None
    encounter_reason_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthAddEncounterReasonResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthAddEncounterReasonResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSetEncounterReasonNoteRequest(ApiModel):
    encounter_id: JsonValue = None
    note_text: JsonValue = None
    append_text: bool = False
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSetEncounterReasonNoteResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSetEncounterReasonNoteResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListConfiguredEncounterReasonsRequest(ApiModel):
    limit: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListConfiguredEncounterReasonsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListConfiguredEncounterReasonsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthCreateEncounterDiagnosisRequest(ApiModel):
    encounter_id: JsonValue = None
    snomed_code: JsonValue = None
    note: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateEncounterDiagnosisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateEncounterDiagnosisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListEncounterDiagnosesRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListEncounterDiagnosesResponse(ConnectorListResponse):
    items: list[AthenaEncounterDiagnosisPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = AthenaEncounterDiagnosisPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListEncounterDiagnosesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthUpdateEncounterDiagnosisRequest(ApiModel):
    encounter_id: JsonValue = None
    diagnosis_id: JsonValue = None
    snomed_code: JsonValue = None
    note: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateEncounterDiagnosisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateEncounterDiagnosisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthDeleteEncounterDiagnosisRequest(ApiModel):
    encounter_id: JsonValue = None
    diagnosis_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteEncounterDiagnosisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteEncounterDiagnosisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetEncounterHpiRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetEncounterHpiResponse(ConnectorResponse):
    data: AthenaHpiPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaHpiPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetEncounterHpiResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateEncounterHpiRequest(ApiModel):
    encounter_id: JsonValue = None
    hpi: JsonValue = None
    template_ids: JsonValue = None
    template_data: JsonValue = None
    hpi_to_ros: JsonValue = None
    replace_section_note: JsonValue = None
    section_note: JsonValue = None
    reported_by: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateEncounterHpiResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateEncounterHpiResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetHpiTemplatesRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetHpiTemplatesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetHpiTemplatesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetReviewOfSystemsRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetReviewOfSystemsResponse(ConnectorResponse):
    data: AthenaReviewOfSystemsPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaReviewOfSystemsPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetReviewOfSystemsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthUpdateReviewOfSystemsRequest(ApiModel):
    encounter_id: JsonValue = None
    hpi_to_ros: JsonValue = None
    reported_by: JsonValue = None
    section_note: JsonValue = None
    template_ids: JsonValue = None
    well_child_ros: JsonValue = None
    review_of_systems: JsonValue = None
    replace_section_note: JsonValue = None
    well_child_reported_by: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthUpdateReviewOfSystemsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthUpdateReviewOfSystemsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCreateEncounterDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    appointment_id: JsonValue = None
    encounter_id: JsonValue = None
    document: JsonValue = None
    document_subclass: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCreateEncounterDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCreateEncounterDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListEncounterDocumentsRequest(ApiModel):
    patient_id: JsonValue = None
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListEncounterDocumentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListEncounterDocumentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthDeleteEncounterDocumentRequest(ApiModel):
    patient_id: JsonValue = None
    encounter_document_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthDeleteEncounterDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthDeleteEncounterDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetQuestionnaireScreenersRequest(ApiModel):
    patient_id: JsonValue = None
    appointment_id: JsonValue = None
    limit: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetQuestionnaireScreenersResponse(ConnectorResponse):
    data: AthenaQuestionnaireScreenerPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaQuestionnaireScreenerPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetQuestionnaireScreenersResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSubmitQuestionnaireScreenerRequest(ApiModel):
    encounter_id: JsonValue = None
    template_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSubmitQuestionnaireScreenerResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSubmitQuestionnaireScreenerResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetQuestionnaireScreenersEncounterRequest(ApiModel):
    encounter_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetQuestionnaireScreenersEncounterResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetQuestionnaireScreenersEncounterResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSubmitScreenerQuestionnaireEncounterRequest(ApiModel):
    encounter_id: JsonValue = None
    score: JsonValue = None
    questionnaire_id: JsonValue = None
    questions: JsonValue = None
    document_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSubmitScreenerQuestionnaireEncounterResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSubmitScreenerQuestionnaireEncounterResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListAdministeredQuestionnaireScreenersRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    show_freetext_answers: JsonValue = None
    limit: JsonValue = None
    offset: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListAdministeredQuestionnaireScreenersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListAdministeredQuestionnaireScreenersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListQuestionnaireScreenersRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListQuestionnaireScreenersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListQuestionnaireScreenersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListProvidersRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListProvidersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListProvidersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetProviderRequest(ApiModel):
    provider_id: JsonValue = None
    department_id: JsonValue = None


@dataclass
class AthenaHealthGetProviderResponse(ConnectorResponse):
    data: AthenaProviderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaProviderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetProviderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetDepartmentRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetDepartmentResponse(ConnectorResponse):
    data: AthenaDepartmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaDepartmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetDepartmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListDepartmentsRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListDepartmentsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListDepartmentsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetPracticeInfoRequest(ApiModel):
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetPracticeInfoResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetPracticeInfoResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthCheckInPatientRequest(ApiModel):
    appointment_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthCheckInPatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthCheckInPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthListClosedClaimsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListClosedClaimsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListClosedClaimsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListOpenClaimsRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListOpenClaimsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListOpenClaimsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListOpenClaimsDetailedRequest(ApiModel):
    patient_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListOpenClaimsDetailedResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListOpenClaimsDetailedResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetClaimRequest(ApiModel):
    claim_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetClaimResponse(ConnectorResponse):
    data: AthenaClaimPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaClaimPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetClaimResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetClinicalProviderRequest(ApiModel):
    clinical_provider_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetClinicalProviderResponse(ConnectorResponse):
    data: AthenaClinicalProviderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = AthenaClinicalProviderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetClinicalProviderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthSearchClinicalProvidersRequest(ApiModel):
    name: JsonValue = None
    state: JsonValue = None
    city: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthSearchClinicalProvidersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthSearchClinicalProvidersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthListCarePlansRequest(ApiModel):
    patient_id: JsonValue = None
    status: JsonValue = None
    category: JsonValue = None
    date: JsonValue = None
    third_party_username: JsonValue = None
    patient_facing_call: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthListCarePlansResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthListCarePlansResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class AthenaHealthGetAssessPlanCarePlanRequest(ApiModel):
    patient_id: JsonValue = None
    assess_plan_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetAssessPlanCarePlanResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetAssessPlanCarePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetCareTeamCarePlanRequest(ApiModel):
    patient_id: JsonValue = None
    care_team_id: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetCareTeamCarePlanResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetCareTeamCarePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetFhirResourceRequest(ApiModel):
    resource_path: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetFhirResourceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetFhirResourceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class AthenaHealthGetFhirResourceBinaryRequest(ApiModel):
    resource_path: JsonValue = None
    department_id: JsonValue = None
    provider_id: JsonValue = None


@dataclass
class AthenaHealthGetFhirResourceBinaryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> AthenaHealthGetFhirResourceBinaryResponse:  # type: ignore[override]
        return cls(data=data)
