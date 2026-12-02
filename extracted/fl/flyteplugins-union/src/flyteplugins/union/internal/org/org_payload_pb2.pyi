from flyteplugins.union.internal.billing import definition_pb2 as _definition_pb2
from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import list_pb2 as _list_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from flyteplugins.union.internal.org import org_definition_pb2 as _org_definition_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CreateRequest(_message.Message):
    __slots__ = ["org"]
    ORG_FIELD_NUMBER: _ClassVar[int]
    org: _org_definition_pb2.Org
    def __init__(self, org: _Optional[_Union[_org_definition_pb2.Org, _Mapping]] = ...) -> None: ...

class CreateResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class GetRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ...) -> None: ...

class GetResponse(_message.Message):
    __slots__ = ["org"]
    ORG_FIELD_NUMBER: _ClassVar[int]
    org: _org_definition_pb2.Org
    def __init__(self, org: _Optional[_Union[_org_definition_pb2.Org, _Mapping]] = ...) -> None: ...

class DeleteRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ...) -> None: ...

class DeleteResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class ListRequest(_message.Message):
    __slots__ = ["request"]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    request: _list_pb2.ListRequest
    def __init__(self, request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class ListResponse(_message.Message):
    __slots__ = ["orgs", "token"]
    ORGS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    orgs: _containers.RepeatedCompositeFieldContainer[_org_definition_pb2.Org]
    token: str
    def __init__(self, orgs: _Optional[_Iterable[_Union[_org_definition_pb2.Org, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class UpdateRequest(_message.Message):
    __slots__ = ["org"]
    ORG_FIELD_NUMBER: _ClassVar[int]
    org: _org_definition_pb2.Org
    def __init__(self, org: _Optional[_Union[_org_definition_pb2.Org, _Mapping]] = ...) -> None: ...

class UpdateResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class BatchUpdateRequest(_message.Message):
    __slots__ = ["orgs"]
    ORGS_FIELD_NUMBER: _ClassVar[int]
    orgs: _containers.RepeatedCompositeFieldContainer[_org_definition_pb2.Org]
    def __init__(self, orgs: _Optional[_Iterable[_Union[_org_definition_pb2.Org, _Mapping]]] = ...) -> None: ...

class BatchUpdateResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class EnsureTunnelDNSRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ...) -> None: ...

class EnsureTunnelDNSResponse(_message.Message):
    __slots__ = ["records_added", "records_modified"]
    RECORDS_ADDED_FIELD_NUMBER: _ClassVar[int]
    RECORDS_MODIFIED_FIELD_NUMBER: _ClassVar[int]
    records_added: int
    records_modified: int
    def __init__(self, records_added: _Optional[int] = ..., records_modified: _Optional[int] = ...) -> None: ...

class EnsureAWSExternalIDRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ...) -> None: ...

class EnsureAWSExternalIDResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class UpdateOrgLimitsRequest(_message.Message):
    __slots__ = ["id", "limits", "reason", "entitlements", "enforcement_overrides"]
    ID_FIELD_NUMBER: _ClassVar[int]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    ENFORCEMENT_OVERRIDES_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    limits: _org_definition_pb2.Limits
    reason: str
    entitlements: _org_definition_pb2.Entitlements
    enforcement_overrides: _org_definition_pb2.EnforcementOverrides
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., limits: _Optional[_Union[_org_definition_pb2.Limits, _Mapping]] = ..., reason: _Optional[str] = ..., entitlements: _Optional[_Union[_org_definition_pb2.Entitlements, _Mapping]] = ..., enforcement_overrides: _Optional[_Union[_org_definition_pb2.EnforcementOverrides, _Mapping]] = ...) -> None: ...

class UpdateOrgLimitsResponse(_message.Message):
    __slots__ = ["limits", "entitlements", "enforcement_overrides", "effective"]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    ENFORCEMENT_OVERRIDES_FIELD_NUMBER: _ClassVar[int]
    EFFECTIVE_FIELD_NUMBER: _ClassVar[int]
    limits: _org_definition_pb2.Limits
    entitlements: _org_definition_pb2.Entitlements
    enforcement_overrides: _org_definition_pb2.EnforcementOverrides
    effective: _org_definition_pb2.EffectiveLimits
    def __init__(self, limits: _Optional[_Union[_org_definition_pb2.Limits, _Mapping]] = ..., entitlements: _Optional[_Union[_org_definition_pb2.Entitlements, _Mapping]] = ..., enforcement_overrides: _Optional[_Union[_org_definition_pb2.EnforcementOverrides, _Mapping]] = ..., effective: _Optional[_Union[_org_definition_pb2.EffectiveLimits, _Mapping]] = ...) -> None: ...

class ResetOrgLimitsRequest(_message.Message):
    __slots__ = ["id", "reason", "limits", "entitlements"]
    ID_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    reason: str
    limits: _containers.RepeatedScalarFieldContainer[_org_definition_pb2.LimitField]
    entitlements: _containers.RepeatedScalarFieldContainer[_org_definition_pb2.EntitlementField]
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., reason: _Optional[str] = ..., limits: _Optional[_Iterable[_Union[_org_definition_pb2.LimitField, str]]] = ..., entitlements: _Optional[_Iterable[_Union[_org_definition_pb2.EntitlementField, str]]] = ...) -> None: ...

class ResetOrgLimitsResponse(_message.Message):
    __slots__ = ["limits", "entitlements", "effective"]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    EFFECTIVE_FIELD_NUMBER: _ClassVar[int]
    limits: _org_definition_pb2.Limits
    entitlements: _org_definition_pb2.Entitlements
    effective: _org_definition_pb2.EffectiveLimits
    def __init__(self, limits: _Optional[_Union[_org_definition_pb2.Limits, _Mapping]] = ..., entitlements: _Optional[_Union[_org_definition_pb2.Entitlements, _Mapping]] = ..., effective: _Optional[_Union[_org_definition_pb2.EffectiveLimits, _Mapping]] = ...) -> None: ...

class UpdateOmnistrateInfoRequest(_message.Message):
    __slots__ = ["id", "omnistrate_info"]
    ID_FIELD_NUMBER: _ClassVar[int]
    OMNISTRATE_INFO_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    omnistrate_info: _org_definition_pb2.OmnistrateInfo
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., omnistrate_info: _Optional[_Union[_org_definition_pb2.OmnistrateInfo, _Mapping]] = ...) -> None: ...

class UpdateOmnistrateInfoResponse(_message.Message):
    __slots__ = ["omnistrate_info"]
    OMNISTRATE_INFO_FIELD_NUMBER: _ClassVar[int]
    omnistrate_info: _org_definition_pb2.OmnistrateInfo
    def __init__(self, omnistrate_info: _Optional[_Union[_org_definition_pb2.OmnistrateInfo, _Mapping]] = ...) -> None: ...

class UpdateLicenseInfoRequest(_message.Message):
    __slots__ = ["id", "license_info"]
    ID_FIELD_NUMBER: _ClassVar[int]
    LICENSE_INFO_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    license_info: _org_definition_pb2.LicenseInfo
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., license_info: _Optional[_Union[_org_definition_pb2.LicenseInfo, _Mapping]] = ...) -> None: ...

class UpdateLicenseInfoResponse(_message.Message):
    __slots__ = ["license_info"]
    LICENSE_INFO_FIELD_NUMBER: _ClassVar[int]
    license_info: _org_definition_pb2.LicenseInfo
    def __init__(self, license_info: _Optional[_Union[_org_definition_pb2.LicenseInfo, _Mapping]] = ...) -> None: ...

class IssueLicenseKeyRequest(_message.Message):
    __slots__ = ["id", "install_id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    INSTALL_ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    install_id: str
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., install_id: _Optional[str] = ...) -> None: ...

class IssueLicenseKeyResponse(_message.Message):
    __slots__ = ["key", "key_id", "expires_at", "plan", "existing"]
    KEY_FIELD_NUMBER: _ClassVar[int]
    KEY_ID_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    PLAN_FIELD_NUMBER: _ClassVar[int]
    EXISTING_FIELD_NUMBER: _ClassVar[int]
    key: str
    key_id: str
    expires_at: _timestamp_pb2.Timestamp
    plan: str
    existing: bool
    def __init__(self, key: _Optional[str] = ..., key_id: _Optional[str] = ..., expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., plan: _Optional[str] = ..., existing: bool = ...) -> None: ...

class ListLicenseKeysRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ...) -> None: ...

class LicenseKey(_message.Message):
    __slots__ = ["key_id", "install_id", "issued_by", "issued_at", "expires_at", "plan", "key"]
    KEY_ID_FIELD_NUMBER: _ClassVar[int]
    INSTALL_ID_FIELD_NUMBER: _ClassVar[int]
    ISSUED_BY_FIELD_NUMBER: _ClassVar[int]
    ISSUED_AT_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    PLAN_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    key_id: str
    install_id: str
    issued_by: str
    issued_at: _timestamp_pb2.Timestamp
    expires_at: _timestamp_pb2.Timestamp
    plan: str
    key: str
    def __init__(self, key_id: _Optional[str] = ..., install_id: _Optional[str] = ..., issued_by: _Optional[str] = ..., issued_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., plan: _Optional[str] = ..., key: _Optional[str] = ...) -> None: ...

class ListLicenseKeysResponse(_message.Message):
    __slots__ = ["keys"]
    KEYS_FIELD_NUMBER: _ClassVar[int]
    keys: _containers.RepeatedCompositeFieldContainer[LicenseKey]
    def __init__(self, keys: _Optional[_Iterable[_Union[LicenseKey, _Mapping]]] = ...) -> None: ...

class ApplyBillingEventRequest(_message.Message):
    __slots__ = ["id", "invoice_payment_failed", "invoice_paid", "payment_method_observed"]
    ID_FIELD_NUMBER: _ClassVar[int]
    INVOICE_PAYMENT_FAILED_FIELD_NUMBER: _ClassVar[int]
    INVOICE_PAID_FIELD_NUMBER: _ClassVar[int]
    PAYMENT_METHOD_OBSERVED_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    invoice_payment_failed: InvoicePaymentFailed
    invoice_paid: InvoicePaid
    payment_method_observed: PaymentMethodObserved
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., invoice_payment_failed: _Optional[_Union[InvoicePaymentFailed, _Mapping]] = ..., invoice_paid: _Optional[_Union[InvoicePaid, _Mapping]] = ..., payment_method_observed: _Optional[_Union[PaymentMethodObserved, _Mapping]] = ...) -> None: ...

class PaymentMethodObserved(_message.Message):
    __slots__ = ["has_default_payment_method", "observed_at", "default_changed_at"]
    HAS_DEFAULT_PAYMENT_METHOD_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_CHANGED_AT_FIELD_NUMBER: _ClassVar[int]
    has_default_payment_method: bool
    observed_at: _timestamp_pb2.Timestamp
    default_changed_at: _timestamp_pb2.Timestamp
    def __init__(self, has_default_payment_method: bool = ..., observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., default_changed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class InvoicePaymentFailed(_message.Message):
    __slots__ = ["invoice_id", "failed_at"]
    INVOICE_ID_FIELD_NUMBER: _ClassVar[int]
    FAILED_AT_FIELD_NUMBER: _ClassVar[int]
    invoice_id: str
    failed_at: _timestamp_pb2.Timestamp
    def __init__(self, invoice_id: _Optional[str] = ..., failed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class InvoicePaid(_message.Message):
    __slots__ = ["invoice_id"]
    INVOICE_ID_FIELD_NUMBER: _ClassVar[int]
    invoice_id: str
    def __init__(self, invoice_id: _Optional[str] = ...) -> None: ...

class ApplyBillingEventResponse(_message.Message):
    __slots__ = ["billing_info"]
    BILLING_INFO_FIELD_NUMBER: _ClassVar[int]
    billing_info: _definition_pb2.BillingInfo
    def __init__(self, billing_info: _Optional[_Union[_definition_pb2.BillingInfo, _Mapping]] = ...) -> None: ...

class ApplyTrialEventRequest(_message.Message):
    __slots__ = ["id", "ended", "converted", "extended", "wind_down_done", "started", "email_sent"]
    ID_FIELD_NUMBER: _ClassVar[int]
    ENDED_FIELD_NUMBER: _ClassVar[int]
    CONVERTED_FIELD_NUMBER: _ClassVar[int]
    EXTENDED_FIELD_NUMBER: _ClassVar[int]
    WIND_DOWN_DONE_FIELD_NUMBER: _ClassVar[int]
    STARTED_FIELD_NUMBER: _ClassVar[int]
    EMAIL_SENT_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    ended: TrialEnded
    converted: TrialConverted
    extended: TrialExtended
    wind_down_done: TrialWindDownDone
    started: TrialStarted
    email_sent: TrialEmailSent
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., ended: _Optional[_Union[TrialEnded, _Mapping]] = ..., converted: _Optional[_Union[TrialConverted, _Mapping]] = ..., extended: _Optional[_Union[TrialExtended, _Mapping]] = ..., wind_down_done: _Optional[_Union[TrialWindDownDone, _Mapping]] = ..., started: _Optional[_Union[TrialStarted, _Mapping]] = ..., email_sent: _Optional[_Union[TrialEmailSent, _Mapping]] = ...) -> None: ...

class TrialEnded(_message.Message):
    __slots__ = ["reason", "ended_at"]
    REASON_FIELD_NUMBER: _ClassVar[int]
    ENDED_AT_FIELD_NUMBER: _ClassVar[int]
    reason: _definition_pb2.TrialEndReason
    ended_at: _timestamp_pb2.Timestamp
    def __init__(self, reason: _Optional[_Union[_definition_pb2.TrialEndReason, str]] = ..., ended_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class TrialConverted(_message.Message):
    __slots__ = ["converted_at", "contract_id"]
    CONVERTED_AT_FIELD_NUMBER: _ClassVar[int]
    CONTRACT_ID_FIELD_NUMBER: _ClassVar[int]
    converted_at: _timestamp_pb2.Timestamp
    contract_id: str
    def __init__(self, converted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., contract_id: _Optional[str] = ...) -> None: ...

class TrialExtended(_message.Message):
    __slots__ = ["extension"]
    EXTENSION_FIELD_NUMBER: _ClassVar[int]
    extension: _definition_pb2.TrialExtension
    def __init__(self, extension: _Optional[_Union[_definition_pb2.TrialExtension, _Mapping]] = ...) -> None: ...

class TrialWindDownDone(_message.Message):
    __slots__ = ["done_at"]
    DONE_AT_FIELD_NUMBER: _ClassVar[int]
    done_at: _timestamp_pb2.Timestamp
    def __init__(self, done_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class TrialStarted(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class TrialEmailSent(_message.Message):
    __slots__ = ["email_key", "sent_at"]
    EMAIL_KEY_FIELD_NUMBER: _ClassVar[int]
    SENT_AT_FIELD_NUMBER: _ClassVar[int]
    email_key: str
    sent_at: _timestamp_pb2.Timestamp
    def __init__(self, email_key: _Optional[str] = ..., sent_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ApplyTrialEventResponse(_message.Message):
    __slots__ = ["billing_info"]
    BILLING_INFO_FIELD_NUMBER: _ClassVar[int]
    billing_info: _definition_pb2.BillingInfo
    def __init__(self, billing_info: _Optional[_Union[_definition_pb2.BillingInfo, _Mapping]] = ...) -> None: ...

class UpdateError(_message.Message):
    __slots__ = ["id", "error_message", "error_code"]
    ID_FIELD_NUMBER: _ClassVar[int]
    ERROR_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    error_message: str
    error_code: int
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., error_message: _Optional[str] = ..., error_code: _Optional[int] = ...) -> None: ...

class BatchUpdateErrors(_message.Message):
    __slots__ = ["errors"]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    errors: _containers.RepeatedCompositeFieldContainer[UpdateError]
    def __init__(self, errors: _Optional[_Iterable[_Union[UpdateError, _Mapping]]] = ...) -> None: ...

class SharedQueue(_message.Message):
    __slots__ = ["queue_name", "owner_org", "enabled", "storage"]
    QUEUE_NAME_FIELD_NUMBER: _ClassVar[int]
    OWNER_ORG_FIELD_NUMBER: _ClassVar[int]
    ENABLED_FIELD_NUMBER: _ClassVar[int]
    STORAGE_FIELD_NUMBER: _ClassVar[int]
    queue_name: str
    owner_org: str
    enabled: bool
    storage: _org_definition_pb2.SharedQueueStorage
    def __init__(self, queue_name: _Optional[str] = ..., owner_org: _Optional[str] = ..., enabled: bool = ..., storage: _Optional[_Union[_org_definition_pb2.SharedQueueStorage, _Mapping]] = ...) -> None: ...

class ListSharedQueuesRequest(_message.Message):
    __slots__ = ["organization"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    organization: str
    def __init__(self, organization: _Optional[str] = ...) -> None: ...

class ListSharedQueuesResponse(_message.Message):
    __slots__ = ["queues"]
    QUEUES_FIELD_NUMBER: _ClassVar[int]
    queues: _containers.RepeatedCompositeFieldContainer[SharedQueue]
    def __init__(self, queues: _Optional[_Iterable[_Union[SharedQueue, _Mapping]]] = ...) -> None: ...

class EnableSharedQueueRequest(_message.Message):
    __slots__ = ["organization", "queue_name", "storage", "secret_access_key"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    QUEUE_NAME_FIELD_NUMBER: _ClassVar[int]
    STORAGE_FIELD_NUMBER: _ClassVar[int]
    SECRET_ACCESS_KEY_FIELD_NUMBER: _ClassVar[int]
    organization: str
    queue_name: str
    storage: _org_definition_pb2.SharedQueueStorage
    secret_access_key: str
    def __init__(self, organization: _Optional[str] = ..., queue_name: _Optional[str] = ..., storage: _Optional[_Union[_org_definition_pb2.SharedQueueStorage, _Mapping]] = ..., secret_access_key: _Optional[str] = ...) -> None: ...

class EnableSharedQueueResponse(_message.Message):
    __slots__ = ["grant"]
    GRANT_FIELD_NUMBER: _ClassVar[int]
    grant: _org_definition_pb2.SharedQueueGrant
    def __init__(self, grant: _Optional[_Union[_org_definition_pb2.SharedQueueGrant, _Mapping]] = ...) -> None: ...

class DisableSharedQueueRequest(_message.Message):
    __slots__ = ["organization", "queue_name"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    QUEUE_NAME_FIELD_NUMBER: _ClassVar[int]
    organization: str
    queue_name: str
    def __init__(self, organization: _Optional[str] = ..., queue_name: _Optional[str] = ...) -> None: ...

class DisableSharedQueueResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class SharedQueueGrantee(_message.Message):
    __slots__ = ["grantee_org", "queue_name", "grant"]
    GRANTEE_ORG_FIELD_NUMBER: _ClassVar[int]
    QUEUE_NAME_FIELD_NUMBER: _ClassVar[int]
    GRANT_FIELD_NUMBER: _ClassVar[int]
    grantee_org: str
    queue_name: str
    grant: _org_definition_pb2.SharedQueueGrant
    def __init__(self, grantee_org: _Optional[str] = ..., queue_name: _Optional[str] = ..., grant: _Optional[_Union[_org_definition_pb2.SharedQueueGrant, _Mapping]] = ...) -> None: ...

class ListSharedQueueGranteesRequest(_message.Message):
    __slots__ = ["owner_org"]
    OWNER_ORG_FIELD_NUMBER: _ClassVar[int]
    owner_org: str
    def __init__(self, owner_org: _Optional[str] = ...) -> None: ...

class ListSharedQueueGranteesResponse(_message.Message):
    __slots__ = ["grantees"]
    GRANTEES_FIELD_NUMBER: _ClassVar[int]
    grantees: _containers.RepeatedCompositeFieldContainer[SharedQueueGrantee]
    def __init__(self, grantees: _Optional[_Iterable[_Union[SharedQueueGrantee, _Mapping]]] = ...) -> None: ...
