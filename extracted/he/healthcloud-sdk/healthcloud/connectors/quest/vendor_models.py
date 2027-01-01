"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class QuestOrderResponse(ApiModel):
    status: Optional[str] = None
    success: bool = False
    response_code: Optional[str] = None
    response_message: Optional[str] = None
    hl7_order_ack: Optional[str] = None
    message_control_id: Optional[str] = None
    order_transaction_uid: Optional[str] = None
    validation_errors: list[str] = field(default_factory=list)
    raw_response: Optional[str] = None

@dataclass
class QuestOrderDocument(ApiModel):
    document_type: Optional[str] = None
    request_status: Optional[str] = None
    response_message: Optional[str] = None
    success: bool = False
    document_data_b64: Optional[str] = None
    aoe_url: Optional[str] = None

@dataclass
class QuestOrderDocumentsResponse(ApiModel):
    documents: list[QuestOrderDocument] = field(default_factory=list)

@dataclass
class QuestHL7MessageContent(ApiModel):
    message: Optional[str] = None
    decoded_message: Optional[str] = None
    control_id: Optional[str] = None

@dataclass
class QuestResultInfo(ApiModel):
    provider_acct_id: Optional[str] = None
    message_control_id: Optional[str] = None
    arrival_date: Optional[JsonValue] = None

@dataclass
class QuestResultDocument(ApiModel):
    document_id: Optional[str] = None
    file_name: Optional[str] = None
    file_mime_type: Optional[str] = None
    document_data: Optional[str] = None
    decoded_document_data_b64: Optional[str] = None
    result_info: Optional[QuestResultInfo] = None

@dataclass
class QuestResultItem(ApiModel):
    result_id: Optional[str] = None
    result_type: Optional[str] = None
    hl7_message: Optional[QuestHL7MessageContent] = None
    documents: list[QuestResultDocument] = field(default_factory=list)

@dataclass
class QuestResultsResponse(ApiModel):
    is_more: bool = False
    request_id: Optional[str] = None
    results: list[QuestResultItem] = field(default_factory=list)
    error_messages: list[str] = field(default_factory=list)
    provider_accounts: Optional[str] = None

@dataclass
class QuestHL7AckMessage(ApiModel):
    message: Optional[str] = None
    control_id: Optional[str] = None

@dataclass
class QuestAckResponse(ApiModel):
    is_more: bool = False
    request_id: Optional[str] = None
    results: Optional[JsonValue] = None
    error_messages: list[str] = field(default_factory=list)
    provider_accounts: Optional[str] = None

@dataclass
class QuestPushResultResponse(ApiModel):
    success: bool = False
    ack_message: Optional[str] = None
    parsed_result: Optional[dict] = None
    error: Optional[str] = None

@dataclass
class QuestCompendiumFileLink(ApiModel):
    file_name: Optional[str] = None
    retrieve_uri: Optional[str] = None
    ack_uri: Optional[str] = None
    related_transaction_id: Optional[str] = None

@dataclass
class QuestCompendiumResponse(ApiModel):
    transaction_id: Optional[str] = None
    full_file_links: list[QuestCompendiumFileLink] = field(default_factory=list)
    delta_file_links: list[QuestCompendiumFileLink] = field(default_factory=list)
    previously_notified_deltas_links: list[QuestCompendiumFileLink] = field(default_factory=list)
    previously_notified_full_file_links: list[QuestCompendiumFileLink] = field(default_factory=list)
    error_message: Optional[str] = None

@dataclass
class QuestCompendiumAckResponse(ApiModel):
    transaction_id: Optional[str] = None
    file_name: Optional[str] = None
    status: Optional[str] = None
    error_message: Optional[str] = None

@dataclass
class CompendiumSyncResult(ApiModel):
    full_files_processed: int = 0
    delta_files_processed: int = 0
    processed_files: list[str] = field(default_factory=list)
    failed_files: list[str] = field(default_factory=list)
    error: Optional[str] = None

@dataclass
class QuestResultNote(ApiModel):
    set_id: int = 0
    source: Optional[str] = None
    comment: Optional[str] = None

@dataclass
class QuestResultAddress(ApiModel):
    street: Optional[str] = None
    other_designation: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    country: Optional[str] = None
    address_type: Optional[str] = None
    county: Optional[str] = None

@dataclass
class QuestResultProvider(ApiModel):
    id: Optional[str] = None
    last_name: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    suffix: Optional[str] = None
    prefix: Optional[str] = None
    identifier_type_code: Optional[str] = None
    professional_suffix: Optional[str] = None

@dataclass
class PatientIdentifier(ApiModel):
    id: Optional[str] = None
    assigning_authority: Optional[str] = None
    identifier_type_code: Optional[str] = None

@dataclass
class QuestPatientResult(ApiModel):
    identifiers: list[PatientIdentifier] = field(default_factory=list)
    lab_accession_id: Optional[str] = None
    medical_record_number: Optional[str] = None
    last_name: Optional[str] = None
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    suffix: Optional[str] = None
    prefix: Optional[str] = None
    name_type_code: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    race_code: Optional[str] = None
    race_text: Optional[str] = None
    address: Optional[QuestResultAddress] = None
    home_phone: Optional[str] = None
    notes: list[QuestResultNote] = field(default_factory=list)

@dataclass
class QuestVisitResult(ApiModel):
    patient_class: Optional[str] = None
    point_of_care: Optional[str] = None
    room: Optional[str] = None
    bed: Optional[str] = None
    facility: Optional[str] = None
    admit_date_time: Optional[str] = None

@dataclass
class QuestOrderInfo(ApiModel):
    order_control: Optional[str] = None
    placer_order_number: Optional[str] = None
    placer_namespace: Optional[str] = None
    filler_order_number: Optional[str] = None
    filler_namespace: Optional[str] = None
    order_status: Optional[str] = None
    ordering_provider: Optional[QuestResultProvider] = None
    ordering_facility_name: Optional[str] = None
    ordering_facility_id: Optional[str] = None
    ordering_facility_address: Optional[QuestResultAddress] = None

@dataclass
class QuestSpecimen(ApiModel):
    set_id: int = 0
    placer_specimen_id: Optional[str] = None
    filler_specimen_id: Optional[str] = None
    specimen_type_code: Optional[str] = None
    specimen_type_text: Optional[str] = None
    specimen_type_coding_system: Optional[str] = None
    collection_amount: Optional[str] = None
    collection_amount_units: Optional[str] = None
    collection_date_time: Optional[str] = None
    received_date_time: Optional[str] = None

@dataclass
class QuestObservationResult(ApiModel):
    set_id: int = 0
    value_type: Optional[str] = None
    observation_code: Optional[str] = None
    observation_text: Optional[str] = None
    observation_coding_system: Optional[str] = None
    alternate_observation_code: Optional[str] = None
    alternate_observation_text: Optional[str] = None
    alternate_coding_system: Optional[str] = None
    observation_sub_id: Optional[str] = None
    raw_value: Optional[str] = None
    value: Optional[str] = None
    numeric_value: Optional[float] = None
    coded_value_code: Optional[str] = None
    coded_value_text: Optional[str] = None
    units: Optional[str] = None
    units_text: Optional[str] = None
    reference_range: Optional[str] = None
    abnormal_flags: Optional[str] = None
    result_status: Optional[str] = None
    observation_date_time: Optional[str] = None
    analysis_date_time: Optional[str] = None
    performing_org_name: Optional[str] = None
    performing_org_clia: Optional[str] = None
    performing_org_address: Optional[QuestResultAddress] = None
    medical_director: Optional[QuestResultProvider] = None
    responsible_observer: Optional[QuestResultProvider] = None
    is_embedded_pdf: bool = False
    embedded_data_source: Optional[str] = None
    embedded_data_type: Optional[str] = None
    embedded_data_encoding: Optional[str] = None
    embedded_data_b64: Optional[str] = None
    notes: list[QuestResultNote] = field(default_factory=list)

@dataclass
class QuestObservationRequest(ApiModel):
    set_id: int = 0
    placer_order_number: Optional[str] = None
    filler_order_number: Optional[str] = None
    test_code: Optional[str] = None
    test_name: Optional[str] = None
    test_coding_system: Optional[str] = None
    alternate_test_code: Optional[str] = None
    alternate_test_name: Optional[str] = None
    alternate_coding_system: Optional[str] = None
    specimen_collection_date_time: Optional[str] = None
    results_report_date_time: Optional[str] = None
    result_status: Optional[str] = None
    specimen_action_code: Optional[str] = None
    result_handling: Optional[str] = None
    has_interactive_insights: bool = False
    ordering_provider: Optional[QuestResultProvider] = None
    parent_observation_identifier: Optional[str] = None
    parent_placer_number: Optional[str] = None
    order_info: Optional[QuestOrderInfo] = None
    specimen: Optional[QuestSpecimen] = None
    results: list[QuestObservationResult] = field(default_factory=list)
    notes: list[QuestResultNote] = field(default_factory=list)

@dataclass
class QuestLabResult(ApiModel):
    sending_application: Optional[str] = None
    sending_facility: Optional[str] = None
    sending_facility_clia: Optional[str] = None
    receiving_facility: Optional[str] = None
    message_date_time: Optional[str] = None
    message_type: Optional[str] = None
    message_control_id: Optional[str] = None
    processing_id: Optional[str] = None
    hl7_version: Optional[str] = None
    sequence_number: Optional[int] = None
    accession_number: Optional[str] = None
    placer_order_number: Optional[str] = None
    patient: Optional[QuestPatientResult] = None
    visit: Optional[QuestVisitResult] = None
    observations: list[QuestObservationRequest] = field(default_factory=list)
