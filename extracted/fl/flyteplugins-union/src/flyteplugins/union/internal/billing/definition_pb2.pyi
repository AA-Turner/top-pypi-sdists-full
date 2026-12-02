from buf.validate import validate_pb2 as _validate_pb2
from google.protobuf import duration_pb2 as _duration_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PlanType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    PLAN_TYPE_UNSPECIFIED: _ClassVar[PlanType]
    PLAN_TYPE_LEGACY_NODE: _ClassVar[PlanType]
    PLAN_TYPE_ENTERPRISE_USAGE_BASED: _ClassVar[PlanType]

class PlanTier(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    PLAN_TIER_UNSPECIFIED: _ClassVar[PlanTier]
    PLAN_TIER_TEAM: _ClassVar[PlanTier]
    PLAN_TIER_ENTERPRISE_1: _ClassVar[PlanTier]
    PLAN_TIER_ENTERPRISE_2: _ClassVar[PlanTier]
    PLAN_TIER_ENTERPRISE_3: _ClassVar[PlanTier]
    PLAN_TIER_ENTERPRISE_4: _ClassVar[PlanTier]
    PLAN_TIER_ENTERPRISE_5: _ClassVar[PlanTier]
    PLAN_TIER_CUSTOM: _ClassVar[PlanTier]
    PLAN_TIER_STARTER: _ClassVar[PlanTier]
    PLAN_TIER_V2_STARTER: _ClassVar[PlanTier]
    PLAN_TIER_V2_TEAM: _ClassVar[PlanTier]
    PLAN_TIER_V2_ENTERPRISE: _ClassVar[PlanTier]

class Duration(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    DURATION_UNSPECIFIED: _ClassVar[Duration]
    DURATION_MONTHLY: _ClassVar[Duration]
    DURATION_QUARTERLY: _ClassVar[Duration]
    DURATION_ANNUAL: _ClassVar[Duration]

class PaymentMethodStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    PAYMENT_METHOD_STATUS_UNSPECIFIED: _ClassVar[PaymentMethodStatus]
    PAYMENT_METHOD_STATUS_MISSING: _ClassVar[PaymentMethodStatus]
    PAYMENT_METHOD_STATUS_PENDING_ACTION: _ClassVar[PaymentMethodStatus]
    PAYMENT_METHOD_STATUS_READY: _ClassVar[PaymentMethodStatus]

class BillingStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    BILLING_STATUS_UNSPECIFIED: _ClassVar[BillingStatus]
    BILLING_STATUS_CURRENT: _ClassVar[BillingStatus]
    BILLING_STATUS_PAST_DUE: _ClassVar[BillingStatus]

class AccessState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    ACCESS_STATE_UNSPECIFIED: _ClassVar[AccessState]
    ACCESS_STATE_ACTIVE: _ClassVar[AccessState]
    ACCESS_STATE_DISABLED: _ClassVar[AccessState]

class TrialPhase(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    TRIAL_PHASE_UNSPECIFIED: _ClassVar[TrialPhase]
    TRIAL_PHASE_ACTIVE: _ClassVar[TrialPhase]
    TRIAL_PHASE_ENDED: _ClassVar[TrialPhase]
    TRIAL_PHASE_CONVERTED: _ClassVar[TrialPhase]
    TRIAL_PHASE_DATA_DELETED: _ClassVar[TrialPhase]

class TrialEndReason(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    TRIAL_END_REASON_UNSPECIFIED: _ClassVar[TrialEndReason]
    TRIAL_END_REASON_TIME_ELAPSED: _ClassVar[TrialEndReason]
    TRIAL_END_REASON_CREDIT_USED: _ClassVar[TrialEndReason]

class TrialConversionPath(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    TRIAL_CONVERSION_PATH_UNSPECIFIED: _ClassVar[TrialConversionPath]
    TRIAL_CONVERSION_PATH_AT_TRIAL_END: _ClassVar[TrialConversionPath]
    TRIAL_CONVERSION_PATH_AFTER_END: _ClassVar[TrialConversionPath]
    TRIAL_CONVERSION_PATH_MARKETPLACE: _ClassVar[TrialConversionPath]
PLAN_TYPE_UNSPECIFIED: PlanType
PLAN_TYPE_LEGACY_NODE: PlanType
PLAN_TYPE_ENTERPRISE_USAGE_BASED: PlanType
PLAN_TIER_UNSPECIFIED: PlanTier
PLAN_TIER_TEAM: PlanTier
PLAN_TIER_ENTERPRISE_1: PlanTier
PLAN_TIER_ENTERPRISE_2: PlanTier
PLAN_TIER_ENTERPRISE_3: PlanTier
PLAN_TIER_ENTERPRISE_4: PlanTier
PLAN_TIER_ENTERPRISE_5: PlanTier
PLAN_TIER_CUSTOM: PlanTier
PLAN_TIER_STARTER: PlanTier
PLAN_TIER_V2_STARTER: PlanTier
PLAN_TIER_V2_TEAM: PlanTier
PLAN_TIER_V2_ENTERPRISE: PlanTier
DURATION_UNSPECIFIED: Duration
DURATION_MONTHLY: Duration
DURATION_QUARTERLY: Duration
DURATION_ANNUAL: Duration
PAYMENT_METHOD_STATUS_UNSPECIFIED: PaymentMethodStatus
PAYMENT_METHOD_STATUS_MISSING: PaymentMethodStatus
PAYMENT_METHOD_STATUS_PENDING_ACTION: PaymentMethodStatus
PAYMENT_METHOD_STATUS_READY: PaymentMethodStatus
BILLING_STATUS_UNSPECIFIED: BillingStatus
BILLING_STATUS_CURRENT: BillingStatus
BILLING_STATUS_PAST_DUE: BillingStatus
ACCESS_STATE_UNSPECIFIED: AccessState
ACCESS_STATE_ACTIVE: AccessState
ACCESS_STATE_DISABLED: AccessState
TRIAL_PHASE_UNSPECIFIED: TrialPhase
TRIAL_PHASE_ACTIVE: TrialPhase
TRIAL_PHASE_ENDED: TrialPhase
TRIAL_PHASE_CONVERTED: TrialPhase
TRIAL_PHASE_DATA_DELETED: TrialPhase
TRIAL_END_REASON_UNSPECIFIED: TrialEndReason
TRIAL_END_REASON_TIME_ELAPSED: TrialEndReason
TRIAL_END_REASON_CREDIT_USED: TrialEndReason
TRIAL_CONVERSION_PATH_UNSPECIFIED: TrialConversionPath
TRIAL_CONVERSION_PATH_AT_TRIAL_END: TrialConversionPath
TRIAL_CONVERSION_PATH_AFTER_END: TrialConversionPath
TRIAL_CONVERSION_PATH_MARKETPLACE: TrialConversionPath

class CustomBillingPlanDetails(_message.Message):
    __slots__ = ["rate_card_name", "annual_commitment_amount_dollars"]
    RATE_CARD_NAME_FIELD_NUMBER: _ClassVar[int]
    ANNUAL_COMMITMENT_AMOUNT_DOLLARS_FIELD_NUMBER: _ClassVar[int]
    rate_card_name: str
    annual_commitment_amount_dollars: float
    def __init__(self, rate_card_name: _Optional[str] = ..., annual_commitment_amount_dollars: _Optional[float] = ...) -> None: ...

class BillingProperties(_message.Message):
    __slots__ = ["plan_type", "plan_tier", "legal_entity_name", "contract_start_time", "contract_end_time", "quickbooks_customer_id", "plan_interval", "plan_length", "allow_commit_rollover", "custom_billing_details", "annual_commitment_amount_dollars", "annual_invoice_amount_dollars", "included_actions_per_month"]
    PLAN_TYPE_FIELD_NUMBER: _ClassVar[int]
    PLAN_TIER_FIELD_NUMBER: _ClassVar[int]
    LEGAL_ENTITY_NAME_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_START_TIME_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_END_TIME_FIELD_NUMBER: _ClassVar[int]
    QUICKBOOKS_CUSTOMER_ID_FIELD_NUMBER: _ClassVar[int]
    PLAN_INTERVAL_FIELD_NUMBER: _ClassVar[int]
    PLAN_LENGTH_FIELD_NUMBER: _ClassVar[int]
    ALLOW_COMMIT_ROLLOVER_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_BILLING_DETAILS_FIELD_NUMBER: _ClassVar[int]
    ANNUAL_COMMITMENT_AMOUNT_DOLLARS_FIELD_NUMBER: _ClassVar[int]
    ANNUAL_INVOICE_AMOUNT_DOLLARS_FIELD_NUMBER: _ClassVar[int]
    INCLUDED_ACTIONS_PER_MONTH_FIELD_NUMBER: _ClassVar[int]
    plan_type: PlanType
    plan_tier: PlanTier
    legal_entity_name: str
    contract_start_time: _timestamp_pb2.Timestamp
    contract_end_time: _timestamp_pb2.Timestamp
    quickbooks_customer_id: str
    plan_interval: Duration
    plan_length: Duration
    allow_commit_rollover: bool
    custom_billing_details: CustomBillingPlanDetails
    annual_commitment_amount_dollars: float
    annual_invoice_amount_dollars: float
    included_actions_per_month: int
    def __init__(self, plan_type: _Optional[_Union[PlanType, str]] = ..., plan_tier: _Optional[_Union[PlanTier, str]] = ..., legal_entity_name: _Optional[str] = ..., contract_start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., contract_end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., quickbooks_customer_id: _Optional[str] = ..., plan_interval: _Optional[_Union[Duration, str]] = ..., plan_length: _Optional[_Union[Duration, str]] = ..., allow_commit_rollover: bool = ..., custom_billing_details: _Optional[_Union[CustomBillingPlanDetails, _Mapping]] = ..., annual_commitment_amount_dollars: _Optional[float] = ..., annual_invoice_amount_dollars: _Optional[float] = ..., included_actions_per_month: _Optional[int] = ...) -> None: ...

class ContractDetails(_message.Message):
    __slots__ = ["contract_id", "applied_contract_version", "free_trial_start_time", "free_trial_end_time", "byoc_details"]
    CONTRACT_ID_FIELD_NUMBER: _ClassVar[int]
    APPLIED_CONTRACT_VERSION_FIELD_NUMBER: _ClassVar[int]
    FREE_TRIAL_START_TIME_FIELD_NUMBER: _ClassVar[int]
    FREE_TRIAL_END_TIME_FIELD_NUMBER: _ClassVar[int]
    BYOC_DETAILS_FIELD_NUMBER: _ClassVar[int]
    contract_id: str
    applied_contract_version: str
    free_trial_start_time: _timestamp_pb2.Timestamp
    free_trial_end_time: _timestamp_pb2.Timestamp
    byoc_details: BYOCDetails
    def __init__(self, contract_id: _Optional[str] = ..., applied_contract_version: _Optional[str] = ..., free_trial_start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., free_trial_end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., byoc_details: _Optional[_Union[BYOCDetails, _Mapping]] = ...) -> None: ...

class BYOCDetails(_message.Message):
    __slots__ = ["contract_id", "billed_quantity", "scheduled_quantity", "next_period_start", "billable_cluster_count", "synced_at"]
    CONTRACT_ID_FIELD_NUMBER: _ClassVar[int]
    BILLED_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    SCHEDULED_QUANTITY_FIELD_NUMBER: _ClassVar[int]
    NEXT_PERIOD_START_FIELD_NUMBER: _ClassVar[int]
    BILLABLE_CLUSTER_COUNT_FIELD_NUMBER: _ClassVar[int]
    SYNCED_AT_FIELD_NUMBER: _ClassVar[int]
    contract_id: str
    billed_quantity: int
    scheduled_quantity: int
    next_period_start: _timestamp_pb2.Timestamp
    billable_cluster_count: int
    synced_at: _timestamp_pb2.Timestamp
    def __init__(self, contract_id: _Optional[str] = ..., billed_quantity: _Optional[int] = ..., scheduled_quantity: _Optional[int] = ..., next_period_start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., billable_cluster_count: _Optional[int] = ..., synced_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class MarketplaceBillingConfig(_message.Message):
    __slots__ = ["channel_partner", "aws", "gcp"]
    CHANNEL_PARTNER_FIELD_NUMBER: _ClassVar[int]
    AWS_FIELD_NUMBER: _ClassVar[int]
    GCP_FIELD_NUMBER: _ClassVar[int]
    channel_partner: str
    aws: AWSMarketplaceBillingConfig
    gcp: GCPMarketplaceBillingConfig
    def __init__(self, channel_partner: _Optional[str] = ..., aws: _Optional[_Union[AWSMarketplaceBillingConfig, _Mapping]] = ..., gcp: _Optional[_Union[GCPMarketplaceBillingConfig, _Mapping]] = ...) -> None: ...

class AWSMarketplaceBillingConfig(_message.Message):
    __slots__ = ["customer_id", "product_code"]
    CUSTOMER_ID_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_CODE_FIELD_NUMBER: _ClassVar[int]
    customer_id: str
    product_code: str
    def __init__(self, customer_id: _Optional[str] = ..., product_code: _Optional[str] = ...) -> None: ...

class GCPMarketplaceBillingConfig(_message.Message):
    __slots__ = ["entitlement_id", "user_account_id", "product_id", "gcp_entitlements_json"]
    ENTITLEMENT_ID_FIELD_NUMBER: _ClassVar[int]
    USER_ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_ID_FIELD_NUMBER: _ClassVar[int]
    GCP_ENTITLEMENTS_JSON_FIELD_NUMBER: _ClassVar[int]
    entitlement_id: str
    user_account_id: str
    product_id: str
    gcp_entitlements_json: str
    def __init__(self, entitlement_id: _Optional[str] = ..., user_account_id: _Optional[str] = ..., product_id: _Optional[str] = ..., gcp_entitlements_json: _Optional[str] = ...) -> None: ...

class StripeBillingConfig(_message.Message):
    __slots__ = ["stripe_customer_id"]
    STRIPE_CUSTOMER_ID_FIELD_NUMBER: _ClassVar[int]
    stripe_customer_id: str
    def __init__(self, stripe_customer_id: _Optional[str] = ...) -> None: ...

class UnpaidInvoice(_message.Message):
    __slots__ = ["invoice_id", "first_failed_at"]
    INVOICE_ID_FIELD_NUMBER: _ClassVar[int]
    FIRST_FAILED_AT_FIELD_NUMBER: _ClassVar[int]
    invoice_id: str
    first_failed_at: _timestamp_pb2.Timestamp
    def __init__(self, invoice_id: _Optional[str] = ..., first_failed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class BillingInfo(_message.Message):
    __slots__ = ["billing_properties", "contract_details", "marketplace_billing_config", "stripe_billing_config", "payment_method_status", "billing_status", "access_state", "access_ends_at", "last_failure_at", "unpaid_invoices", "payment_method_observed_at", "default_payment_method_changed_at", "trial_state"]
    BILLING_PROPERTIES_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_DETAILS_FIELD_NUMBER: _ClassVar[int]
    MARKETPLACE_BILLING_CONFIG_FIELD_NUMBER: _ClassVar[int]
    STRIPE_BILLING_CONFIG_FIELD_NUMBER: _ClassVar[int]
    PAYMENT_METHOD_STATUS_FIELD_NUMBER: _ClassVar[int]
    BILLING_STATUS_FIELD_NUMBER: _ClassVar[int]
    ACCESS_STATE_FIELD_NUMBER: _ClassVar[int]
    ACCESS_ENDS_AT_FIELD_NUMBER: _ClassVar[int]
    LAST_FAILURE_AT_FIELD_NUMBER: _ClassVar[int]
    UNPAID_INVOICES_FIELD_NUMBER: _ClassVar[int]
    PAYMENT_METHOD_OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_PAYMENT_METHOD_CHANGED_AT_FIELD_NUMBER: _ClassVar[int]
    TRIAL_STATE_FIELD_NUMBER: _ClassVar[int]
    billing_properties: BillingProperties
    contract_details: ContractDetails
    marketplace_billing_config: MarketplaceBillingConfig
    stripe_billing_config: StripeBillingConfig
    payment_method_status: PaymentMethodStatus
    billing_status: BillingStatus
    access_state: AccessState
    access_ends_at: _timestamp_pb2.Timestamp
    last_failure_at: _timestamp_pb2.Timestamp
    unpaid_invoices: _containers.RepeatedCompositeFieldContainer[UnpaidInvoice]
    payment_method_observed_at: _timestamp_pb2.Timestamp
    default_payment_method_changed_at: _timestamp_pb2.Timestamp
    trial_state: TrialState
    def __init__(self, billing_properties: _Optional[_Union[BillingProperties, _Mapping]] = ..., contract_details: _Optional[_Union[ContractDetails, _Mapping]] = ..., marketplace_billing_config: _Optional[_Union[MarketplaceBillingConfig, _Mapping]] = ..., stripe_billing_config: _Optional[_Union[StripeBillingConfig, _Mapping]] = ..., payment_method_status: _Optional[_Union[PaymentMethodStatus, str]] = ..., billing_status: _Optional[_Union[BillingStatus, str]] = ..., access_state: _Optional[_Union[AccessState, str]] = ..., access_ends_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., last_failure_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., unpaid_invoices: _Optional[_Iterable[_Union[UnpaidInvoice, _Mapping]]] = ..., payment_method_observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., default_payment_method_changed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., trial_state: _Optional[_Union[TrialState, _Mapping]] = ...) -> None: ...

class TrialState(_message.Message):
    __slots__ = ["phase", "ended_at", "end_reason", "converted_at", "conversion_path", "wind_down_done_at", "extensions", "emails_sent", "converted_contract_id"]
    class EmailsSentEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _timestamp_pb2.Timestamp
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
    PHASE_FIELD_NUMBER: _ClassVar[int]
    ENDED_AT_FIELD_NUMBER: _ClassVar[int]
    END_REASON_FIELD_NUMBER: _ClassVar[int]
    CONVERTED_AT_FIELD_NUMBER: _ClassVar[int]
    CONVERSION_PATH_FIELD_NUMBER: _ClassVar[int]
    WIND_DOWN_DONE_AT_FIELD_NUMBER: _ClassVar[int]
    EXTENSIONS_FIELD_NUMBER: _ClassVar[int]
    EMAILS_SENT_FIELD_NUMBER: _ClassVar[int]
    CONVERTED_CONTRACT_ID_FIELD_NUMBER: _ClassVar[int]
    phase: TrialPhase
    ended_at: _timestamp_pb2.Timestamp
    end_reason: TrialEndReason
    converted_at: _timestamp_pb2.Timestamp
    conversion_path: TrialConversionPath
    wind_down_done_at: _timestamp_pb2.Timestamp
    extensions: _containers.RepeatedCompositeFieldContainer[TrialExtension]
    emails_sent: _containers.MessageMap[str, _timestamp_pb2.Timestamp]
    converted_contract_id: str
    def __init__(self, phase: _Optional[_Union[TrialPhase, str]] = ..., ended_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., end_reason: _Optional[_Union[TrialEndReason, str]] = ..., converted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., conversion_path: _Optional[_Union[TrialConversionPath, str]] = ..., wind_down_done_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., extensions: _Optional[_Iterable[_Union[TrialExtension, _Mapping]]] = ..., emails_sent: _Optional[_Mapping[str, _timestamp_pb2.Timestamp]] = ..., converted_contract_id: _Optional[str] = ...) -> None: ...

class TrialExtension(_message.Message):
    __slots__ = ["added_time", "added_credit_cents", "new_trial_end", "granted_by", "reason", "granted_at"]
    ADDED_TIME_FIELD_NUMBER: _ClassVar[int]
    ADDED_CREDIT_CENTS_FIELD_NUMBER: _ClassVar[int]
    NEW_TRIAL_END_FIELD_NUMBER: _ClassVar[int]
    GRANTED_BY_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    GRANTED_AT_FIELD_NUMBER: _ClassVar[int]
    added_time: _duration_pb2.Duration
    added_credit_cents: int
    new_trial_end: _timestamp_pb2.Timestamp
    granted_by: str
    reason: str
    granted_at: _timestamp_pb2.Timestamp
    def __init__(self, added_time: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ..., added_credit_cents: _Optional[int] = ..., new_trial_end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., granted_by: _Optional[str] = ..., reason: _Optional[str] = ..., granted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
