from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import HealthieAcceptedInsurancePlan as HealthieAcceptedInsurancePlanPayload
from .vendor_models import HealthieApiKeyObject as HealthieApiKeyObjectPayload
from .vendor_models import HealthieAppointment as HealthieAppointmentPayload
from .vendor_models import HealthieAppointmentBookingWarning as HealthieAppointmentBookingWarningPayload
from .vendor_models import HealthieAppointmentSetting as HealthieAppointmentSettingPayload
from .vendor_models import HealthieAppointmentType as HealthieAppointmentTypePayload
from .vendor_models import HealthieAvailability as HealthieAvailabilityPayload
from .vendor_models import HealthieBillingItem as HealthieBillingItemPayload
from .vendor_models import HealthieCarePlan as HealthieCarePlanPayload
from .vendor_models import HealthieCms1500 as HealthieCms1500Payload
from .vendor_models import HealthieCompleteCcdaReconciliationResult as HealthieCompleteCcdaReconciliationResultPayload
from .vendor_models import HealthieCompletedOnboardingItem as HealthieCompletedOnboardingItemPayload
from .vendor_models import HealthieConversation as HealthieConversationPayload
from .vendor_models import HealthieConversationMembership as HealthieConversationMembershipPayload
from .vendor_models import HealthieCustomModuleForm as HealthieCustomModuleFormPayload
from .vendor_models import HealthieDocument as HealthieDocumentPayload
from .vendor_models import HealthieEntry as HealthieEntryPayload
from .vendor_models import HealthieEpisodeOfCare as HealthieEpisodeOfCarePayload
from .vendor_models import HealthieFamilyHistoryCondition as HealthieFamilyHistoryConditionPayload
from .vendor_models import HealthieFormAnswerGroup as HealthieFormAnswerGroupPayload
from .vendor_models import HealthieGoal as HealthieGoalPayload
from .vendor_models import HealthieGoalHistory as HealthieGoalHistoryPayload
from .vendor_models import HealthieImmunization as HealthieImmunizationPayload
from .vendor_models import HealthieInsurancePayment as HealthieInsurancePaymentPayload
from .vendor_models import HealthieInsurancePaymentConnection as HealthieInsurancePaymentConnectionPayload
from .vendor_models import HealthieInsurancePlan as HealthieInsurancePlanPayload
from .vendor_models import HealthieInvoice as HealthieInvoicePayload
from .vendor_models import HealthieLabOrder as HealthieLabOrderPayload
from .vendor_models import HealthieLabResult as HealthieLabResultPayload
from .vendor_models import HealthieLinkEncounterResult as HealthieLinkEncounterResultPayload
from .vendor_models import HealthieLocation as HealthieLocationPayload
from .vendor_models import HealthieMedication as HealthieMedicationPayload
from .vendor_models import HealthieNote as HealthieNotePayload
from .vendor_models import HealthieOffering as HealthieOfferingPayload
from .vendor_models import HealthieOnboardingFlow as HealthieOnboardingFlowPayload
from .vendor_models import HealthieOnboardingItem as HealthieOnboardingItemPayload
from .vendor_models import HealthieOrganization as HealthieOrganizationPayload
from .vendor_models import HealthieOrganizationMembership as HealthieOrganizationMembershipPayload
from .vendor_models import HealthieParseCcdaDocumentResult as HealthieParseCcdaDocumentResultPayload
from .vendor_models import HealthiePatientEncounter as HealthiePatientEncounterPayload
from .vendor_models import HealthiePharmacy as HealthiePharmacyPayload
from .vendor_models import HealthieReceivedFax as HealthieReceivedFaxPayload
from .vendor_models import HealthieSentFax as HealthieSentFaxPayload
from .vendor_models import HealthieSuperBill as HealthieSuperBillPayload
from .vendor_models import HealthieTag as HealthieTagPayload
from .vendor_models import HealthieTask as HealthieTaskPayload
from .vendor_models import HealthieUser as HealthieUserPayload
from .vendor_models import HealthieUserGroup as HealthieUserGroupPayload


@dataclass
class HealthieCreateApiKeyResponse(ConnectorResponse):
    data: HealthieApiKeyObjectPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieApiKeyObjectPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateApiKeyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteApiKeyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteApiKeyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetApiKeysResponse(ConnectorResponse):
    data: HealthieApiKeyObjectPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieApiKeyObjectPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetApiKeysResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetCurrentUserIdResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetCurrentUserIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetCurrentUserResponse(ConnectorResponse):
    data: HealthieUserPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieUserPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetCurrentUserResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreatePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdatePatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdatePatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieSearchPatientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieSearchPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieGetPatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientJsonResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientJsonResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieSignUpPatientResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieSignUpPatientResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieBulkUpdateClientsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieBulkUpdateClientsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateUserResponse(ConnectorResponse):
    data: HealthieUserPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieUserPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateUserResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieListPatientsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieListPatientsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieCreateLocationResponse(ConnectorResponse):
    data: HealthieLocationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLocationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateLocationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateLocationResponse(ConnectorResponse):
    data: HealthieLocationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLocationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateLocationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAppointmentTypeResponse(ConnectorResponse):
    data: HealthieAppointmentTypePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentTypePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAppointmentTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAppointmentTypesResponse(ConnectorResponse):
    data: HealthieAppointmentTypePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentTypePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAppointmentTypesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateAppointmentTypeResponse(ConnectorResponse):
    data: HealthieAppointmentTypePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentTypePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateAppointmentTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateAppointmentTypeResponse(ConnectorResponse):
    data: HealthieAppointmentTypePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentTypePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateAppointmentTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteAppointmentTypeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteAppointmentTypeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAppointmentSettingResponse(ConnectorResponse):
    data: HealthieAppointmentSettingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentSettingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAppointmentSettingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateAppointmentSettingResponse(ConnectorResponse):
    data: HealthieAppointmentSettingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentSettingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateAppointmentSettingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateAppointmentSettingResponse(ConnectorResponse):
    data: HealthieAppointmentSettingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentSettingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateAppointmentSettingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAppointmentResponse(ConnectorResponse):
    data: HealthieAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAppointmentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAppointmentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateAppointmentResponse(ConnectorResponse):
    data: HealthieAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateAppointmentResponse(ConnectorResponse):
    data: HealthieAppointmentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteAppointmentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteAppointmentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAppointmentBookingWarningsResponse(ConnectorResponse):
    data: HealthieAppointmentBookingWarningPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAppointmentBookingWarningPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAppointmentBookingWarningsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAvailabilitiesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAvailabilitiesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAvailabilityResponse(ConnectorResponse):
    data: HealthieAvailabilityPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAvailabilityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAvailabilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateAvailabilityResponse(ConnectorResponse):
    data: HealthieAvailabilityPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAvailabilityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateAvailabilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateAvailabilitiesBulkResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateAvailabilitiesBulkResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieEditAvailabilityResponse(ConnectorResponse):
    data: HealthieAvailabilityPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAvailabilityPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieEditAvailabilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteAvailabilityResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteAvailabilityResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetDaysAvailableForRangeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetDaysAvailableForRangeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAvailableSlotsForRangeResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAvailableSlotsForRangeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCompleteCheckoutResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCompleteCheckoutResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieFindAndBookFirstAvailableSlotResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieFindAndBookFirstAvailableSlotResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetBillingItemsResponse(ConnectorResponse):
    data: HealthieBillingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieBillingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetBillingItemsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetBillingItemResponse(ConnectorResponse):
    data: HealthieBillingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieBillingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetBillingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateBillingItemResponse(ConnectorResponse):
    data: HealthieBillingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieBillingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateBillingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateBillingItemResponse(ConnectorResponse):
    data: HealthieBillingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieBillingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateBillingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteBillingItemResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteBillingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetInvoicesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetInvoicesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetInvoiceResponse(ConnectorResponse):
    data: HealthieInvoicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInvoicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetInvoiceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateInvoiceResponse(ConnectorResponse):
    data: HealthieInvoicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInvoicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateInvoiceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateInvoiceResponse(ConnectorResponse):
    data: HealthieInvoicePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInvoicePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateInvoiceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteInvoiceResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteInvoiceResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOfferingResponse(ConnectorResponse):
    data: HealthieOfferingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOfferingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOfferingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOfferingsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOfferingsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateOfferingResponse(ConnectorResponse):
    data: HealthieOfferingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOfferingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateOfferingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateOfferingResponse(ConnectorResponse):
    data: HealthieOfferingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOfferingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateOfferingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCopyOfferingResponse(ConnectorResponse):
    data: HealthieOfferingPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOfferingPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCopyOfferingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteOfferingResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteOfferingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetInsurancePaymentsResponse(ConnectorResponse):
    data: HealthieInsurancePaymentConnectionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInsurancePaymentConnectionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetInsurancePaymentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateInsurancePaymentResponse(ConnectorResponse):
    data: HealthieInsurancePaymentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInsurancePaymentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateInsurancePaymentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateManualInsurancePaymentResponse(ConnectorResponse):
    data: HealthieInsurancePaymentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInsurancePaymentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateManualInsurancePaymentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateInsurancePaymentDepositStatusResponse(ConnectorResponse):
    data: HealthieInsurancePaymentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieInsurancePaymentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateInsurancePaymentDepositStatusResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteManualInsurancePaymentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteManualInsurancePaymentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieStorePaymentCardResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieStorePaymentCardResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetInsurancePlansResponse(ConnectorListResponse):
    items: list[HealthieInsurancePlanPayload] = field(default_factory=list)
    item_type: ClassVar[type[ApiModel]] = HealthieInsurancePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetInsurancePlansResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieAcceptInsurancePlansResponse(ConnectorResponse):
    data: HealthieAcceptedInsurancePlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieAcceptedInsurancePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieAcceptInsurancePlansResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieRemoveAcceptedInsurancePlanResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieRemoveAcceptedInsurancePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetSuperBillsResponse(ConnectorResponse):
    data: HealthieSuperBillPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSuperBillPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetSuperBillsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetSuperBillResponse(ConnectorResponse):
    data: HealthieSuperBillPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSuperBillPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetSuperBillResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateSuperBillResponse(ConnectorResponse):
    data: HealthieSuperBillPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSuperBillPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateSuperBillResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateSuperBillResponse(ConnectorResponse):
    data: HealthieSuperBillPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSuperBillPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateSuperBillResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteSuperBillResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteSuperBillResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetCms1500sResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetCms1500sResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetCms1500Response(ConnectorResponse):
    data: HealthieCms1500Payload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCms1500Payload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetCms1500Response:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateCms1500Response(ConnectorResponse):
    data: HealthieCms1500Payload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCms1500Payload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateCms1500Response:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateCms1500Response(ConnectorResponse):
    data: HealthieCms1500Payload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCms1500Payload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateCms1500Response:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteCms1500Response(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteCms1500Response:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdatePatientInsuranceBillingResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdatePatientInsuranceBillingResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetFormResponse(ConnectorResponse):
    data: HealthieCustomModuleFormPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCustomModuleFormPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetFormsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetFormsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateFormResponse(ConnectorResponse):
    data: HealthieCustomModuleFormPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCustomModuleFormPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateFormResponse(ConnectorResponse):
    data: HealthieCustomModuleFormPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCustomModuleFormPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteFormResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCopyFormResponse(ConnectorResponse):
    data: HealthieCustomModuleFormPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCustomModuleFormPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCopyFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieShareFormResponse(ConnectorResponse):
    data: HealthieCustomModuleFormPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCustomModuleFormPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieShareFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateFormAnswerGroupResponse(ConnectorResponse):
    data: HealthieFormAnswerGroupPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieFormAnswerGroupPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateFormAnswerGroupResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetFormAnswerGroupsResponse(ConnectorResponse):
    data: HealthieFormAnswerGroupPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieFormAnswerGroupPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetFormAnswerGroupsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieFillLabResultReviewFormResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieFillLabResultReviewFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOnboardingFlowsResponse(ConnectorResponse):
    data: HealthieOnboardingFlowPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingFlowPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOnboardingFlowsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOnboardingFlowResponse(ConnectorResponse):
    data: HealthieOnboardingFlowPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingFlowPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOnboardingFlowResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateOnboardingFlowResponse(ConnectorResponse):
    data: HealthieOnboardingFlowPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingFlowPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateOnboardingFlowResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateOnboardingFlowResponse(ConnectorResponse):
    data: HealthieOnboardingFlowPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingFlowPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateOnboardingFlowResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteOnboardingFlowResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteOnboardingFlowResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOnboardingItemResponse(ConnectorResponse):
    data: HealthieOnboardingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOnboardingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateOnboardingItemResponse(ConnectorResponse):
    data: HealthieOnboardingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateOnboardingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateOnboardingItemResponse(ConnectorResponse):
    data: HealthieOnboardingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOnboardingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateOnboardingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteOnboardingItemResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteOnboardingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetAvailableItemTypesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetAvailableItemTypesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetUnassociatedCompletedOnboardingItemsResponse(ConnectorResponse):
    data: HealthieCompletedOnboardingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCompletedOnboardingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetUnassociatedCompletedOnboardingItemsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateCompletedOnboardingItemResponse(ConnectorResponse):
    data: HealthieCompletedOnboardingItemPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCompletedOnboardingItemPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateCompletedOnboardingItemResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetFormCompletionRequestsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetFormCompletionRequestsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateFormCompletionRequestResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateFormCompletionRequestResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteFormCompletionRequestResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteFormCompletionRequestResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateOpenLoopFormResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateOpenLoopFormResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetDocumentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetDocumentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientDocumentsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientDocumentsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetDocumentResponse(ConnectorResponse):
    data: HealthieDocumentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieDocumentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateDocumentResponse(ConnectorResponse):
    data: HealthieDocumentPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieDocumentPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteDocumentResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientNotesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientNotesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateNoteResponse(ConnectorResponse):
    data: HealthieNotePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieNotePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateNoteResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreatePersonalizationQuestionnaireResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreatePersonalizationQuestionnaireResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetConversationResponse(ConnectorResponse):
    data: HealthieConversationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieConversationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetConversationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetConversationMembershipsResponse(ConnectorResponse):
    data: HealthieConversationMembershipPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieConversationMembershipPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetConversationMembershipsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateConversationResponse(ConnectorResponse):
    data: HealthieConversationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieConversationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateConversationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateConversationResponse(ConnectorResponse):
    data: HealthieConversationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieConversationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateConversationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCloseConversationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCloseConversationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieSendChatMessageResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieSendChatMessageResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetSentFaxesResponse(ConnectorResponse):
    data: HealthieSentFaxPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSentFaxPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetSentFaxesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetSentFaxResponse(ConnectorResponse):
    data: HealthieSentFaxPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSentFaxPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetSentFaxResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieSendFaxResponse(ConnectorResponse):
    data: HealthieSentFaxPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieSentFaxPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieSendFaxResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetReceivedFaxesResponse(ConnectorResponse):
    data: HealthieReceivedFaxPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieReceivedFaxPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetReceivedFaxesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetReceivedFaxResponse(ConnectorResponse):
    data: HealthieReceivedFaxPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieReceivedFaxPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetReceivedFaxResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetEntriesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetEntriesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetEntryResponse(ConnectorResponse):
    data: HealthieEntryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieEntryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetEntryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateEntryResponse(ConnectorResponse):
    data: HealthieEntryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieEntryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateEntryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateEntryResponse(ConnectorResponse):
    data: HealthieEntryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieEntryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateEntryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteEntryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteEntryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateMetricEntryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateMetricEntryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetMetricEntriesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetMetricEntriesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetGoalsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetGoalsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetGoalResponse(ConnectorResponse):
    data: HealthieGoalPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieGoalPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetGoalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateGoalResponse(ConnectorResponse):
    data: HealthieGoalPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieGoalPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateGoalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateGoalResponse(ConnectorResponse):
    data: HealthieGoalPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieGoalPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateGoalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteGoalResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteGoalResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetGoalHistoriesResponse(ConnectorResponse):
    data: HealthieGoalHistoryPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieGoalHistoryPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetGoalHistoriesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetTaskResponse(ConnectorResponse):
    data: HealthieTaskPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieTaskPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetTaskResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetTasksResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetTasksResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateTaskResponse(ConnectorResponse):
    data: HealthieTaskPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieTaskPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateTaskResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateTaskResponse(ConnectorResponse):
    data: HealthieTaskPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieTaskPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateTaskResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteTaskResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteTaskResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieMarkTasksAsSeenResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieMarkTasksAsSeenResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetCarePlansResponse(ConnectorResponse):
    data: HealthieCarePlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCarePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetCarePlansResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetCarePlanResponse(ConnectorResponse):
    data: HealthieCarePlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCarePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetCarePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateCarePlanResponse(ConnectorResponse):
    data: HealthieCarePlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCarePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateCarePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateCarePlanResponse(ConnectorResponse):
    data: HealthieCarePlanPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCarePlanPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateCarePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteCarePlanResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteCarePlanResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetProgramsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetProgramsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieGetProgramResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetProgramResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateProgramResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateProgramResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateProgramResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateProgramResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteProgramResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteProgramResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientEncounterResponse(ConnectorResponse):
    data: HealthiePatientEncounterPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthiePatientEncounterPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientEncounterResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetEpisodesOfCareResponse(ConnectorResponse):
    data: HealthieEpisodeOfCarePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieEpisodeOfCarePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetEpisodesOfCareResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateEpisodeOfCareResponse(ConnectorResponse):
    data: HealthieEpisodeOfCarePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieEpisodeOfCarePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateEpisodeOfCareResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateEpisodeOfCareResponse(ConnectorResponse):
    data: HealthieEpisodeOfCarePayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieEpisodeOfCarePayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateEpisodeOfCareResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteEpisodeOfCareResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteEpisodeOfCareResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieLinkEncountersToEpisodeResponse(ConnectorResponse):
    data: HealthieLinkEncounterResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLinkEncounterResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieLinkEncountersToEpisodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUnlinkEncountersFromEpisodeResponse(ConnectorResponse):
    data: HealthieLinkEncounterResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLinkEncounterResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUnlinkEncountersFromEpisodeResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieParseCcdaDocumentResponse(ConnectorResponse):
    data: HealthieParseCcdaDocumentResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieParseCcdaDocumentResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieParseCcdaDocumentResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCompleteCcdaReconciliationResponse(ConnectorResponse):
    data: HealthieCompleteCcdaReconciliationResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieCompleteCcdaReconciliationResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCompleteCcdaReconciliationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientDiagnosesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientDiagnosesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieAddDiagnosisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieAddDiagnosisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateDiagnosisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateDiagnosisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieRemoveDiagnosisResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieRemoveDiagnosisResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieBulkUpdateDiagnosesResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieBulkUpdateDiagnosesResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientProblemsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientProblemsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateFamilyHistoryResponse(ConnectorResponse):
    data: HealthieFamilyHistoryConditionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieFamilyHistoryConditionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateFamilyHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateFamilyHistoryResponse(ConnectorResponse):
    data: HealthieFamilyHistoryConditionPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieFamilyHistoryConditionPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateFamilyHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteFamilyHistoryResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteFamilyHistoryResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientImmunizationsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientImmunizationsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateImmunizationResponse(ConnectorResponse):
    data: HealthieImmunizationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieImmunizationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateImmunizationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateImmunizationResponse(ConnectorResponse):
    data: HealthieImmunizationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieImmunizationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateImmunizationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetMedicationsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetMedicationsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateMedicationResponse(ConnectorResponse):
    data: HealthieMedicationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieMedicationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateMedicationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateMedicationResponse(ConnectorResponse):
    data: HealthieMedicationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieMedicationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateMedicationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteMedicationResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteMedicationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetLabOrdersResponse(ConnectorResponse):
    data: HealthieLabOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLabOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetLabOrdersResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetLabOrderResponse(ConnectorResponse):
    data: HealthieLabOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLabOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetLabOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateLabOrderResponse(ConnectorResponse):
    data: HealthieLabOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLabOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateLabOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateRupaOrderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateRupaOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateLabOrderResponse(ConnectorResponse):
    data: HealthieLabOrderPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLabOrderPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateLabOrderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetLabResultResponse(ConnectorResponse):
    data: HealthieLabResultPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieLabResultPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetLabResultResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPharmacyResponse(ConnectorResponse):
    data: HealthiePharmacyPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthiePharmacyPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieSearchPharmaciesResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieSearchPharmaciesResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieAddPharmacyResponse(ConnectorResponse):
    data: HealthiePharmacyPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthiePharmacyPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieAddPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetPatientDefaultPharmacyResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetPatientDefaultPharmacyResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOrganizationDetailedResponse(ConnectorResponse):
    data: HealthieOrganizationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOrganizationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOrganizationDetailedResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieListOrganizationMembersResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieListOrganizationMembersResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieCreateOrganizationMembershipResponse(ConnectorResponse):
    data: HealthieOrganizationMembershipPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOrganizationMembershipPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateOrganizationMembershipResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateOrganizationMembershipResponse(ConnectorResponse):
    data: HealthieOrganizationMembershipPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOrganizationMembershipPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateOrganizationMembershipResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteOrganizationMembershipResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteOrganizationMembershipResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOrganizationResponse(ConnectorResponse):
    data: HealthieOrganizationPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieOrganizationPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOrganizationResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetDietitianIdResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetDietitianIdResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetOrganizationMembersResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetOrganizationMembersResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetProviderResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetProviderResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetUserGroupResponse(ConnectorResponse):
    data: HealthieUserGroupPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieUserGroupPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetUserGroupResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetUserGroupsResponse(ConnectorResponse):
    data: HealthieUserGroupPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieUserGroupPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetUserGroupsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieCreateUserGroupResponse(ConnectorResponse):
    data: HealthieUserGroupPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieUserGroupPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateUserGroupResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateUserGroupResponse(ConnectorResponse):
    data: HealthieUserGroupPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieUserGroupPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateUserGroupResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteUserGroupResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteUserGroupResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieGetTagsResponse(ConnectorListResponse):
    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieGetTagsResponse:  # type: ignore[override]
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("items", "data", "results", "records"):
                if key in data:
                    return cls(items=data[key])
            return cls(items=[data])
        return cls(items=[] if data is None else [data])


@dataclass
class HealthieCreateTagResponse(ConnectorResponse):
    data: HealthieTagPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieTagPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieCreateTagResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieUpdateTagResponse(ConnectorResponse):
    data: HealthieTagPayload | None = None
    payload_type: ClassVar[type[ApiModel]] = HealthieTagPayload

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieUpdateTagResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieDeleteTagResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieDeleteTagResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieBulkApplyTagsResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieBulkApplyTagsResponse:  # type: ignore[override]
        return cls(data=data)


@dataclass
class HealthieRemoveAppliedTagResponse(ConnectorResponse):
    data: JsonValue | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> HealthieRemoveAppliedTagResponse:  # type: ignore[override]
        return cls(data=data)
