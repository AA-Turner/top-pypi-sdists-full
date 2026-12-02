from flyteplugins.union.internal.billing import definition_pb2 as _definition_pb2
from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.flyteidl.core import identifier_pb2 as _identifier_pb2_1
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import wrappers_pb2 as _wrappers_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class LimitStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    LIMIT_STATUS_UNSPECIFIED: _ClassVar[LimitStatus]
    LIMIT_STATUS_DEFAULT: _ClassVar[LimitStatus]
    LIMIT_STATUS_LIFTED: _ClassVar[LimitStatus]
    LIMIT_STATUS_ENTERPRISE: _ClassVar[LimitStatus]

class EnterpriseTrigger(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    ENTERPRISE_TRIGGER_UNSPECIFIED: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_CLUSTERS: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_MULTI_REGION_MULTI_CLOUD: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_PRIVATE_NETWORKING: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_CUSTOMER_SECRETS_BACKEND: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_CUSTOM_RBAC: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_COMMITTED_CAPACITY: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_RETENTION: _ClassVar[EnterpriseTrigger]
    ENTERPRISE_TRIGGER_OBSERVABILITY_EXPORT: _ClassVar[EnterpriseTrigger]

class ServerlessOrgState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    UNDEFINED: _ClassVar[ServerlessOrgState]
    PROVISIONED: _ClassVar[ServerlessOrgState]
    READONLY: _ClassVar[ServerlessOrgState]
    PROVISIONING: _ClassVar[ServerlessOrgState]

class ServerlessBillingState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    UNSPECIFIED: _ClassVar[ServerlessBillingState]
    IDLE: _ClassVar[ServerlessBillingState]
    PROCESSING: _ClassVar[ServerlessBillingState]
    ERROR: _ClassVar[ServerlessBillingState]

class TenantType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    TENANT_TYPE_UNSPECIFIED: _ClassVar[TenantType]
    SERVERLESS: _ClassVar[TenantType]
    BYOK: _ClassVar[TenantType]
    SELF_MANAGED: _ClassVar[TenantType]
    MANAGED_PLUS: _ClassVar[TenantType]

class TenantProvisioningType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    TENANT_PROVISIONING_TYPE_UNSPECIFIED: _ClassVar[TenantProvisioningType]
    TENANT_PROVISIONING_TYPE_UNION_MANAGED: _ClassVar[TenantProvisioningType]
    TENANT_PROVISIONING_TYPE_SELF_SERVE: _ClassVar[TenantProvisioningType]

class LimitField(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    LIMIT_FIELD_UNSPECIFIED: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_ACTIVE_TRIGGERS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_CONCURRENT_TRACKED_RUNS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_CONCURRENT_TRACKED_ACTIONS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_ACTIONS_PER_TRACKED_RUN: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_TRACKED_RUNS_PER_MONTH: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_CLUSTERS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_CONCURRENT_ACTIONS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_CONCURRENT_RUNS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_QUEUE_DEPTH: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_ACTIONS_PER_RUN: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_REGISTERED_TRIGGERS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_ACTIVE_APPS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_NAMED_ARTIFACTS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_CUSTOM_QUEUES: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_SECRETS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_OAUTH_APPS_AND_API_KEYS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_USERS: _ClassVar[LimitField]
    LIMIT_FIELD_MAX_ACTIVE_LOG_STREAMS: _ClassVar[LimitField]
    LIMIT_FIELD_INVENTORY_RPS: _ClassVar[LimitField]
    LIMIT_FIELD_CREATE_RUN_RPS: _ClassVar[LimitField]
    LIMIT_FIELD_RUNTIME_RPS: _ClassVar[LimitField]
    LIMIT_FIELD_TERMINAL_RUNS_HISTORY_DAYS: _ClassVar[LimitField]
    LIMIT_FIELD_TRENDS_HISTORY_DAYS: _ClassVar[LimitField]

class EntitlementField(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    ENTITLEMENT_FIELD_UNSPECIFIED: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_ALLOWED_CLOUDS: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_BYO_VPC: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_SSO_SAML: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_CMEK: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_CUSTOMER_SECRETS_BACKEND: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_MULTI_REGION_MULTI_CLOUD: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_BRING_YOUR_OWN_KEY: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_PRIVATE_CONTROL_PLANE_ENDPOINT: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_PROXY_ONLY_EGRESS: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_PRIVATE_IMAGE_REGISTRY: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_FAST_COLD_STARTS: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_COST_INSIGHTS: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_VOLUMES: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_OPTIMIZED_DATA_PLANE_DEPLOYMENTS: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_DISTRIBUTED_FRAMEWORKS: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_DYNAMIC_RESOURCE_SCHEDULING: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_CUSTOM_CLOUD_CONFIGURATION: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_CUSTOM_RBAC_NAMESPACE_TOPOLOGY: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_OBSERVABILITY_EXPORT: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_COMMITTED_CAPACITY: _ClassVar[EntitlementField]
    ENTITLEMENT_FIELD_SINGLE_TENANT_CONTROL_PLANE: _ClassVar[EntitlementField]

class EnforcementMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    ENFORCEMENT_MODE_UNSPECIFIED: _ClassVar[EnforcementMode]
    ENFORCEMENT_MODE_OFF: _ClassVar[EnforcementMode]
    ENFORCEMENT_MODE_LOG_ONLY: _ClassVar[EnforcementMode]
    ENFORCEMENT_MODE_ENFORCE: _ClassVar[EnforcementMode]
LIMIT_STATUS_UNSPECIFIED: LimitStatus
LIMIT_STATUS_DEFAULT: LimitStatus
LIMIT_STATUS_LIFTED: LimitStatus
LIMIT_STATUS_ENTERPRISE: LimitStatus
ENTERPRISE_TRIGGER_UNSPECIFIED: EnterpriseTrigger
ENTERPRISE_TRIGGER_CLUSTERS: EnterpriseTrigger
ENTERPRISE_TRIGGER_MULTI_REGION_MULTI_CLOUD: EnterpriseTrigger
ENTERPRISE_TRIGGER_PRIVATE_NETWORKING: EnterpriseTrigger
ENTERPRISE_TRIGGER_CUSTOMER_SECRETS_BACKEND: EnterpriseTrigger
ENTERPRISE_TRIGGER_CUSTOM_RBAC: EnterpriseTrigger
ENTERPRISE_TRIGGER_COMMITTED_CAPACITY: EnterpriseTrigger
ENTERPRISE_TRIGGER_RETENTION: EnterpriseTrigger
ENTERPRISE_TRIGGER_OBSERVABILITY_EXPORT: EnterpriseTrigger
UNDEFINED: ServerlessOrgState
PROVISIONED: ServerlessOrgState
READONLY: ServerlessOrgState
PROVISIONING: ServerlessOrgState
UNSPECIFIED: ServerlessBillingState
IDLE: ServerlessBillingState
PROCESSING: ServerlessBillingState
ERROR: ServerlessBillingState
TENANT_TYPE_UNSPECIFIED: TenantType
SERVERLESS: TenantType
BYOK: TenantType
SELF_MANAGED: TenantType
MANAGED_PLUS: TenantType
TENANT_PROVISIONING_TYPE_UNSPECIFIED: TenantProvisioningType
TENANT_PROVISIONING_TYPE_UNION_MANAGED: TenantProvisioningType
TENANT_PROVISIONING_TYPE_SELF_SERVE: TenantProvisioningType
LIMIT_FIELD_UNSPECIFIED: LimitField
LIMIT_FIELD_MAX_ACTIVE_TRIGGERS: LimitField
LIMIT_FIELD_MAX_CONCURRENT_TRACKED_RUNS: LimitField
LIMIT_FIELD_MAX_CONCURRENT_TRACKED_ACTIONS: LimitField
LIMIT_FIELD_MAX_ACTIONS_PER_TRACKED_RUN: LimitField
LIMIT_FIELD_MAX_TRACKED_RUNS_PER_MONTH: LimitField
LIMIT_FIELD_MAX_CLUSTERS: LimitField
LIMIT_FIELD_MAX_CONCURRENT_ACTIONS: LimitField
LIMIT_FIELD_MAX_CONCURRENT_RUNS: LimitField
LIMIT_FIELD_MAX_QUEUE_DEPTH: LimitField
LIMIT_FIELD_MAX_ACTIONS_PER_RUN: LimitField
LIMIT_FIELD_MAX_REGISTERED_TRIGGERS: LimitField
LIMIT_FIELD_MAX_ACTIVE_APPS: LimitField
LIMIT_FIELD_MAX_NAMED_ARTIFACTS: LimitField
LIMIT_FIELD_MAX_CUSTOM_QUEUES: LimitField
LIMIT_FIELD_MAX_SECRETS: LimitField
LIMIT_FIELD_MAX_OAUTH_APPS_AND_API_KEYS: LimitField
LIMIT_FIELD_MAX_USERS: LimitField
LIMIT_FIELD_MAX_ACTIVE_LOG_STREAMS: LimitField
LIMIT_FIELD_INVENTORY_RPS: LimitField
LIMIT_FIELD_CREATE_RUN_RPS: LimitField
LIMIT_FIELD_RUNTIME_RPS: LimitField
LIMIT_FIELD_TERMINAL_RUNS_HISTORY_DAYS: LimitField
LIMIT_FIELD_TRENDS_HISTORY_DAYS: LimitField
ENTITLEMENT_FIELD_UNSPECIFIED: EntitlementField
ENTITLEMENT_FIELD_ALLOWED_CLOUDS: EntitlementField
ENTITLEMENT_FIELD_BYO_VPC: EntitlementField
ENTITLEMENT_FIELD_SSO_SAML: EntitlementField
ENTITLEMENT_FIELD_CMEK: EntitlementField
ENTITLEMENT_FIELD_CUSTOMER_SECRETS_BACKEND: EntitlementField
ENTITLEMENT_FIELD_MULTI_REGION_MULTI_CLOUD: EntitlementField
ENTITLEMENT_FIELD_BRING_YOUR_OWN_KEY: EntitlementField
ENTITLEMENT_FIELD_PRIVATE_CONTROL_PLANE_ENDPOINT: EntitlementField
ENTITLEMENT_FIELD_PROXY_ONLY_EGRESS: EntitlementField
ENTITLEMENT_FIELD_PRIVATE_IMAGE_REGISTRY: EntitlementField
ENTITLEMENT_FIELD_FAST_COLD_STARTS: EntitlementField
ENTITLEMENT_FIELD_COST_INSIGHTS: EntitlementField
ENTITLEMENT_FIELD_VOLUMES: EntitlementField
ENTITLEMENT_FIELD_OPTIMIZED_DATA_PLANE_DEPLOYMENTS: EntitlementField
ENTITLEMENT_FIELD_DISTRIBUTED_FRAMEWORKS: EntitlementField
ENTITLEMENT_FIELD_DYNAMIC_RESOURCE_SCHEDULING: EntitlementField
ENTITLEMENT_FIELD_CUSTOM_CLOUD_CONFIGURATION: EntitlementField
ENTITLEMENT_FIELD_CUSTOM_RBAC_NAMESPACE_TOPOLOGY: EntitlementField
ENTITLEMENT_FIELD_OBSERVABILITY_EXPORT: EntitlementField
ENTITLEMENT_FIELD_COMMITTED_CAPACITY: EntitlementField
ENTITLEMENT_FIELD_SINGLE_TENANT_CONTROL_PLANE: EntitlementField
ENFORCEMENT_MODE_UNSPECIFIED: EnforcementMode
ENFORCEMENT_MODE_OFF: EnforcementMode
ENFORCEMENT_MODE_LOG_ONLY: EnforcementMode
ENFORCEMENT_MODE_ENFORCE: EnforcementMode

class Org(_message.Message):
    __slots__ = ["info"]
    INFO_FIELD_NUMBER: _ClassVar[int]
    info: Info
    def __init__(self, info: _Optional[_Union[Info, _Mapping]] = ...) -> None: ...

class Info(_message.Message):
    __slots__ = ["id", "display_preferences", "authorization_preferences", "execution_properties", "parent", "serverless_info", "tenant_properties", "created_at", "billing_info", "limits", "onboarding_properties", "external_integrations", "entitlements", "enforcement_overrides", "effective", "license_info", "shared_queues"]
    class SharedQueuesEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: SharedQueueGrant
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[SharedQueueGrant, _Mapping]] = ...) -> None: ...
    ID_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_PREFERENCES_FIELD_NUMBER: _ClassVar[int]
    AUTHORIZATION_PREFERENCES_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_PROPERTIES_FIELD_NUMBER: _ClassVar[int]
    PARENT_FIELD_NUMBER: _ClassVar[int]
    SERVERLESS_INFO_FIELD_NUMBER: _ClassVar[int]
    TENANT_PROPERTIES_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    BILLING_INFO_FIELD_NUMBER: _ClassVar[int]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    ONBOARDING_PROPERTIES_FIELD_NUMBER: _ClassVar[int]
    EXTERNAL_INTEGRATIONS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    ENFORCEMENT_OVERRIDES_FIELD_NUMBER: _ClassVar[int]
    EFFECTIVE_FIELD_NUMBER: _ClassVar[int]
    LICENSE_INFO_FIELD_NUMBER: _ClassVar[int]
    SHARED_QUEUES_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.OrgIdentifier
    display_preferences: DisplayPreferences
    authorization_preferences: AuthorizationPreferences
    execution_properties: ExecutionProperties
    parent: str
    serverless_info: ServerlessInfo
    tenant_properties: TenantProperties
    created_at: _timestamp_pb2.Timestamp
    billing_info: _definition_pb2.BillingInfo
    limits: Limits
    onboarding_properties: OnboardingProperties
    external_integrations: ExternalIntegrations
    entitlements: Entitlements
    enforcement_overrides: EnforcementOverrides
    effective: EffectiveLimits
    license_info: LicenseInfo
    shared_queues: _containers.MessageMap[str, SharedQueueGrant]
    def __init__(self, id: _Optional[_Union[_identifier_pb2.OrgIdentifier, _Mapping]] = ..., display_preferences: _Optional[_Union[DisplayPreferences, _Mapping]] = ..., authorization_preferences: _Optional[_Union[AuthorizationPreferences, _Mapping]] = ..., execution_properties: _Optional[_Union[ExecutionProperties, _Mapping]] = ..., parent: _Optional[str] = ..., serverless_info: _Optional[_Union[ServerlessInfo, _Mapping]] = ..., tenant_properties: _Optional[_Union[TenantProperties, _Mapping]] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., billing_info: _Optional[_Union[_definition_pb2.BillingInfo, _Mapping]] = ..., limits: _Optional[_Union[Limits, _Mapping]] = ..., onboarding_properties: _Optional[_Union[OnboardingProperties, _Mapping]] = ..., external_integrations: _Optional[_Union[ExternalIntegrations, _Mapping]] = ..., entitlements: _Optional[_Union[Entitlements, _Mapping]] = ..., enforcement_overrides: _Optional[_Union[EnforcementOverrides, _Mapping]] = ..., effective: _Optional[_Union[EffectiveLimits, _Mapping]] = ..., license_info: _Optional[_Union[LicenseInfo, _Mapping]] = ..., shared_queues: _Optional[_Mapping[str, SharedQueueGrant]] = ...) -> None: ...

class SharedQueueGrant(_message.Message):
    __slots__ = ["owner_org", "created_by", "created_at", "storage"]
    OWNER_ORG_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    STORAGE_FIELD_NUMBER: _ClassVar[int]
    owner_org: str
    created_by: str
    created_at: _timestamp_pb2.Timestamp
    storage: SharedQueueStorage
    def __init__(self, owner_org: _Optional[str] = ..., created_by: _Optional[str] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., storage: _Optional[_Union[SharedQueueStorage, _Mapping]] = ...) -> None: ...

class SharedQueueStorage(_message.Message):
    __slots__ = ["endpoint", "bucket", "region", "access_key_id", "secret_name"]
    ENDPOINT_FIELD_NUMBER: _ClassVar[int]
    BUCKET_FIELD_NUMBER: _ClassVar[int]
    REGION_FIELD_NUMBER: _ClassVar[int]
    ACCESS_KEY_ID_FIELD_NUMBER: _ClassVar[int]
    SECRET_NAME_FIELD_NUMBER: _ClassVar[int]
    endpoint: str
    bucket: str
    region: str
    access_key_id: str
    secret_name: str
    def __init__(self, endpoint: _Optional[str] = ..., bucket: _Optional[str] = ..., region: _Optional[str] = ..., access_key_id: _Optional[str] = ..., secret_name: _Optional[str] = ...) -> None: ...

class LicenseInfo(_message.Message):
    __slots__ = ["paid_until", "updated_at", "keys_expire_by"]
    PAID_UNTIL_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    KEYS_EXPIRE_BY_FIELD_NUMBER: _ClassVar[int]
    paid_until: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    keys_expire_by: _timestamp_pb2.Timestamp
    def __init__(self, paid_until: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., keys_expire_by: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ExternalIntegrations(_message.Message):
    __slots__ = ["omnistrate"]
    OMNISTRATE_FIELD_NUMBER: _ClassVar[int]
    omnistrate: OmnistrateInfo
    def __init__(self, omnistrate: _Optional[_Union[OmnistrateInfo, _Mapping]] = ...) -> None: ...

class OmnistrateInfo(_message.Message):
    __slots__ = ["omnistrate_org_id", "omnistrate_user_id", "subscription_id", "deployment_id", "marketplace_registration_id", "marketplace_contract_id", "state", "last_error", "updated_at"]
    OMNISTRATE_ORG_ID_FIELD_NUMBER: _ClassVar[int]
    OMNISTRATE_USER_ID_FIELD_NUMBER: _ClassVar[int]
    SUBSCRIPTION_ID_FIELD_NUMBER: _ClassVar[int]
    DEPLOYMENT_ID_FIELD_NUMBER: _ClassVar[int]
    MARKETPLACE_REGISTRATION_ID_FIELD_NUMBER: _ClassVar[int]
    MARKETPLACE_CONTRACT_ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    LAST_ERROR_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    omnistrate_org_id: str
    omnistrate_user_id: str
    subscription_id: str
    deployment_id: str
    marketplace_registration_id: str
    marketplace_contract_id: str
    state: str
    last_error: str
    updated_at: _timestamp_pb2.Timestamp
    def __init__(self, omnistrate_org_id: _Optional[str] = ..., omnistrate_user_id: _Optional[str] = ..., subscription_id: _Optional[str] = ..., deployment_id: _Optional[str] = ..., marketplace_registration_id: _Optional[str] = ..., marketplace_contract_id: _Optional[str] = ..., state: _Optional[str] = ..., last_error: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class Limits(_message.Message):
    __slots__ = ["max_active_triggers", "max_concurrent_tracked_runs", "max_concurrent_tracked_actions", "max_actions_per_tracked_run", "max_tracked_runs_per_month", "max_clusters", "max_concurrent_actions", "max_concurrent_runs", "max_queue_depth", "max_actions_per_run", "max_registered_triggers", "max_active_apps", "max_named_artifacts", "max_custom_queues", "max_secrets", "max_oauth_apps_and_api_keys", "max_users", "max_active_log_streams", "inventory_rps", "create_run_rps", "runtime_rps", "terminal_runs_history_days", "trends_history_days"]
    MAX_ACTIVE_TRIGGERS_FIELD_NUMBER: _ClassVar[int]
    MAX_CONCURRENT_TRACKED_RUNS_FIELD_NUMBER: _ClassVar[int]
    MAX_CONCURRENT_TRACKED_ACTIONS_FIELD_NUMBER: _ClassVar[int]
    MAX_ACTIONS_PER_TRACKED_RUN_FIELD_NUMBER: _ClassVar[int]
    MAX_TRACKED_RUNS_PER_MONTH_FIELD_NUMBER: _ClassVar[int]
    MAX_CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    MAX_CONCURRENT_ACTIONS_FIELD_NUMBER: _ClassVar[int]
    MAX_CONCURRENT_RUNS_FIELD_NUMBER: _ClassVar[int]
    MAX_QUEUE_DEPTH_FIELD_NUMBER: _ClassVar[int]
    MAX_ACTIONS_PER_RUN_FIELD_NUMBER: _ClassVar[int]
    MAX_REGISTERED_TRIGGERS_FIELD_NUMBER: _ClassVar[int]
    MAX_ACTIVE_APPS_FIELD_NUMBER: _ClassVar[int]
    MAX_NAMED_ARTIFACTS_FIELD_NUMBER: _ClassVar[int]
    MAX_CUSTOM_QUEUES_FIELD_NUMBER: _ClassVar[int]
    MAX_SECRETS_FIELD_NUMBER: _ClassVar[int]
    MAX_OAUTH_APPS_AND_API_KEYS_FIELD_NUMBER: _ClassVar[int]
    MAX_USERS_FIELD_NUMBER: _ClassVar[int]
    MAX_ACTIVE_LOG_STREAMS_FIELD_NUMBER: _ClassVar[int]
    INVENTORY_RPS_FIELD_NUMBER: _ClassVar[int]
    CREATE_RUN_RPS_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_RPS_FIELD_NUMBER: _ClassVar[int]
    TERMINAL_RUNS_HISTORY_DAYS_FIELD_NUMBER: _ClassVar[int]
    TRENDS_HISTORY_DAYS_FIELD_NUMBER: _ClassVar[int]
    max_active_triggers: int
    max_concurrent_tracked_runs: int
    max_concurrent_tracked_actions: int
    max_actions_per_tracked_run: int
    max_tracked_runs_per_month: int
    max_clusters: int
    max_concurrent_actions: int
    max_concurrent_runs: int
    max_queue_depth: int
    max_actions_per_run: int
    max_registered_triggers: int
    max_active_apps: int
    max_named_artifacts: int
    max_custom_queues: int
    max_secrets: int
    max_oauth_apps_and_api_keys: int
    max_users: int
    max_active_log_streams: int
    inventory_rps: int
    create_run_rps: int
    runtime_rps: int
    terminal_runs_history_days: int
    trends_history_days: int
    def __init__(self, max_active_triggers: _Optional[int] = ..., max_concurrent_tracked_runs: _Optional[int] = ..., max_concurrent_tracked_actions: _Optional[int] = ..., max_actions_per_tracked_run: _Optional[int] = ..., max_tracked_runs_per_month: _Optional[int] = ..., max_clusters: _Optional[int] = ..., max_concurrent_actions: _Optional[int] = ..., max_concurrent_runs: _Optional[int] = ..., max_queue_depth: _Optional[int] = ..., max_actions_per_run: _Optional[int] = ..., max_registered_triggers: _Optional[int] = ..., max_active_apps: _Optional[int] = ..., max_named_artifacts: _Optional[int] = ..., max_custom_queues: _Optional[int] = ..., max_secrets: _Optional[int] = ..., max_oauth_apps_and_api_keys: _Optional[int] = ..., max_users: _Optional[int] = ..., max_active_log_streams: _Optional[int] = ..., inventory_rps: _Optional[int] = ..., create_run_rps: _Optional[int] = ..., runtime_rps: _Optional[int] = ..., terminal_runs_history_days: _Optional[int] = ..., trends_history_days: _Optional[int] = ...) -> None: ...

class Entitlements(_message.Message):
    __slots__ = ["allowed_clouds", "byo_vpc", "sso_saml", "cmek", "customer_secrets_backend", "multi_region_multi_cloud", "bring_your_own_key", "private_control_plane_endpoint", "proxy_only_egress", "private_image_registry", "fast_cold_starts", "cost_insights", "volumes", "optimized_data_plane_deployments", "distributed_frameworks", "dynamic_resource_scheduling", "custom_cloud_configuration", "custom_rbac_namespace_topology", "observability_export", "committed_capacity", "single_tenant_control_plane"]
    ALLOWED_CLOUDS_FIELD_NUMBER: _ClassVar[int]
    BYO_VPC_FIELD_NUMBER: _ClassVar[int]
    SSO_SAML_FIELD_NUMBER: _ClassVar[int]
    CMEK_FIELD_NUMBER: _ClassVar[int]
    CUSTOMER_SECRETS_BACKEND_FIELD_NUMBER: _ClassVar[int]
    MULTI_REGION_MULTI_CLOUD_FIELD_NUMBER: _ClassVar[int]
    BRING_YOUR_OWN_KEY_FIELD_NUMBER: _ClassVar[int]
    PRIVATE_CONTROL_PLANE_ENDPOINT_FIELD_NUMBER: _ClassVar[int]
    PROXY_ONLY_EGRESS_FIELD_NUMBER: _ClassVar[int]
    PRIVATE_IMAGE_REGISTRY_FIELD_NUMBER: _ClassVar[int]
    FAST_COLD_STARTS_FIELD_NUMBER: _ClassVar[int]
    COST_INSIGHTS_FIELD_NUMBER: _ClassVar[int]
    VOLUMES_FIELD_NUMBER: _ClassVar[int]
    OPTIMIZED_DATA_PLANE_DEPLOYMENTS_FIELD_NUMBER: _ClassVar[int]
    DISTRIBUTED_FRAMEWORKS_FIELD_NUMBER: _ClassVar[int]
    DYNAMIC_RESOURCE_SCHEDULING_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_CLOUD_CONFIGURATION_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_RBAC_NAMESPACE_TOPOLOGY_FIELD_NUMBER: _ClassVar[int]
    OBSERVABILITY_EXPORT_FIELD_NUMBER: _ClassVar[int]
    COMMITTED_CAPACITY_FIELD_NUMBER: _ClassVar[int]
    SINGLE_TENANT_CONTROL_PLANE_FIELD_NUMBER: _ClassVar[int]
    allowed_clouds: _containers.RepeatedScalarFieldContainer[str]
    byo_vpc: bool
    sso_saml: bool
    cmek: bool
    customer_secrets_backend: bool
    multi_region_multi_cloud: bool
    bring_your_own_key: bool
    private_control_plane_endpoint: bool
    proxy_only_egress: bool
    private_image_registry: bool
    fast_cold_starts: bool
    cost_insights: bool
    volumes: bool
    optimized_data_plane_deployments: bool
    distributed_frameworks: bool
    dynamic_resource_scheduling: bool
    custom_cloud_configuration: bool
    custom_rbac_namespace_topology: bool
    observability_export: bool
    committed_capacity: bool
    single_tenant_control_plane: bool
    def __init__(self, allowed_clouds: _Optional[_Iterable[str]] = ..., byo_vpc: bool = ..., sso_saml: bool = ..., cmek: bool = ..., customer_secrets_backend: bool = ..., multi_region_multi_cloud: bool = ..., bring_your_own_key: bool = ..., private_control_plane_endpoint: bool = ..., proxy_only_egress: bool = ..., private_image_registry: bool = ..., fast_cold_starts: bool = ..., cost_insights: bool = ..., volumes: bool = ..., optimized_data_plane_deployments: bool = ..., distributed_frameworks: bool = ..., dynamic_resource_scheduling: bool = ..., custom_cloud_configuration: bool = ..., custom_rbac_namespace_topology: bool = ..., observability_export: bool = ..., committed_capacity: bool = ..., single_tenant_control_plane: bool = ...) -> None: ...

class EffectiveLimits(_message.Message):
    __slots__ = ["limits", "entitlements", "tier_defaults_version", "tier_default_limits", "tier_default_entitlements", "limit_status", "entitlement_status", "enterprise_triggers"]
    class LimitStatusEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: LimitStatus
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[LimitStatus, str]] = ...) -> None: ...
    class EntitlementStatusEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: LimitStatus
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[LimitStatus, str]] = ...) -> None: ...
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    TIER_DEFAULTS_VERSION_FIELD_NUMBER: _ClassVar[int]
    TIER_DEFAULT_LIMITS_FIELD_NUMBER: _ClassVar[int]
    TIER_DEFAULT_ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    LIMIT_STATUS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENT_STATUS_FIELD_NUMBER: _ClassVar[int]
    ENTERPRISE_TRIGGERS_FIELD_NUMBER: _ClassVar[int]
    limits: Limits
    entitlements: Entitlements
    tier_defaults_version: str
    tier_default_limits: Limits
    tier_default_entitlements: Entitlements
    limit_status: _containers.ScalarMap[str, LimitStatus]
    entitlement_status: _containers.ScalarMap[str, LimitStatus]
    enterprise_triggers: _containers.RepeatedScalarFieldContainer[EnterpriseTrigger]
    def __init__(self, limits: _Optional[_Union[Limits, _Mapping]] = ..., entitlements: _Optional[_Union[Entitlements, _Mapping]] = ..., tier_defaults_version: _Optional[str] = ..., tier_default_limits: _Optional[_Union[Limits, _Mapping]] = ..., tier_default_entitlements: _Optional[_Union[Entitlements, _Mapping]] = ..., limit_status: _Optional[_Mapping[str, LimitStatus]] = ..., entitlement_status: _Optional[_Mapping[str, LimitStatus]] = ..., enterprise_triggers: _Optional[_Iterable[_Union[EnterpriseTrigger, str]]] = ...) -> None: ...

class ServerlessInfo(_message.Message):
    __slots__ = ["onboarding_version", "service_sha", "onboarded_time", "build_task_version", "state", "offboarding_time", "billing", "cluster_resource_states", "default_workspace_definition_task_version"]
    class ClusterResourceState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = []
        CLUSTER_RESOURCE_STATE_UNSPECIFIED: _ClassVar[ServerlessInfo.ClusterResourceState]
        CLUSTER_RESOURCE_STATE_PROVISIONED: _ClassVar[ServerlessInfo.ClusterResourceState]
        CLUSTER_RESOURCE_STATE_DEPROVISIONED: _ClassVar[ServerlessInfo.ClusterResourceState]
    CLUSTER_RESOURCE_STATE_UNSPECIFIED: ServerlessInfo.ClusterResourceState
    CLUSTER_RESOURCE_STATE_PROVISIONED: ServerlessInfo.ClusterResourceState
    CLUSTER_RESOURCE_STATE_DEPROVISIONED: ServerlessInfo.ClusterResourceState
    class ClusterResourceStatesEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: ServerlessInfo.ClusterResourceState
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[ServerlessInfo.ClusterResourceState, str]] = ...) -> None: ...
    ONBOARDING_VERSION_FIELD_NUMBER: _ClassVar[int]
    SERVICE_SHA_FIELD_NUMBER: _ClassVar[int]
    ONBOARDED_TIME_FIELD_NUMBER: _ClassVar[int]
    BUILD_TASK_VERSION_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    OFFBOARDING_TIME_FIELD_NUMBER: _ClassVar[int]
    BILLING_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_RESOURCE_STATES_FIELD_NUMBER: _ClassVar[int]
    DEFAULT_WORKSPACE_DEFINITION_TASK_VERSION_FIELD_NUMBER: _ClassVar[int]
    onboarding_version: str
    service_sha: str
    onboarded_time: _timestamp_pb2.Timestamp
    build_task_version: str
    state: ServerlessOrgState
    offboarding_time: _timestamp_pb2.Timestamp
    billing: ServerlessBilling
    cluster_resource_states: _containers.ScalarMap[str, ServerlessInfo.ClusterResourceState]
    default_workspace_definition_task_version: str
    def __init__(self, onboarding_version: _Optional[str] = ..., service_sha: _Optional[str] = ..., onboarded_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., build_task_version: _Optional[str] = ..., state: _Optional[_Union[ServerlessOrgState, str]] = ..., offboarding_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., billing: _Optional[_Union[ServerlessBilling, _Mapping]] = ..., cluster_resource_states: _Optional[_Mapping[str, ServerlessInfo.ClusterResourceState]] = ..., default_workspace_definition_task_version: _Optional[str] = ...) -> None: ...

class ServerlessBilling(_message.Message):
    __slots__ = ["state", "state_last_updated", "most_recent_execution"]
    STATE_FIELD_NUMBER: _ClassVar[int]
    STATE_LAST_UPDATED_FIELD_NUMBER: _ClassVar[int]
    MOST_RECENT_EXECUTION_FIELD_NUMBER: _ClassVar[int]
    state: ServerlessBillingState
    state_last_updated: _timestamp_pb2.Timestamp
    most_recent_execution: _identifier_pb2_1.WorkflowExecutionIdentifier
    def __init__(self, state: _Optional[_Union[ServerlessBillingState, str]] = ..., state_last_updated: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., most_recent_execution: _Optional[_Union[_identifier_pb2_1.WorkflowExecutionIdentifier, _Mapping]] = ...) -> None: ...

class DisplayPreferences(_message.Message):
    __slots__ = ["logo_url"]
    LOGO_URL_FIELD_NUMBER: _ClassVar[int]
    logo_url: str
    def __init__(self, logo_url: _Optional[str] = ...) -> None: ...

class AuthorizationPreferences(_message.Message):
    __slots__ = ["default_policy"]
    DEFAULT_POLICY_FIELD_NUMBER: _ClassVar[int]
    default_policy: str
    def __init__(self, default_policy: _Optional[str] = ...) -> None: ...

class ExecutionProperties(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class TenantProperties(_message.Message):
    __slots__ = ["tenant_type", "provisioned_api_keys", "zero_trust_enabled", "tenant_provisioning_type"]
    class ProvisionedApiKeysEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: bool
        def __init__(self, key: _Optional[str] = ..., value: bool = ...) -> None: ...
    TENANT_TYPE_FIELD_NUMBER: _ClassVar[int]
    PROVISIONED_API_KEYS_FIELD_NUMBER: _ClassVar[int]
    ZERO_TRUST_ENABLED_FIELD_NUMBER: _ClassVar[int]
    TENANT_PROVISIONING_TYPE_FIELD_NUMBER: _ClassVar[int]
    tenant_type: TenantType
    provisioned_api_keys: _containers.ScalarMap[str, bool]
    zero_trust_enabled: _wrappers_pb2.BoolValue
    tenant_provisioning_type: TenantProvisioningType
    def __init__(self, tenant_type: _Optional[_Union[TenantType, str]] = ..., provisioned_api_keys: _Optional[_Mapping[str, bool]] = ..., zero_trust_enabled: _Optional[_Union[_wrappers_pb2.BoolValue, _Mapping]] = ..., tenant_provisioning_type: _Optional[_Union[TenantProvisioningType, str]] = ...) -> None: ...

class OnboardingProperties(_message.Message):
    __slots__ = ["enable_walkthrough_tutorials"]
    ENABLE_WALKTHROUGH_TUTORIALS_FIELD_NUMBER: _ClassVar[int]
    enable_walkthrough_tutorials: _wrappers_pb2.BoolValue
    def __init__(self, enable_walkthrough_tutorials: _Optional[_Union[_wrappers_pb2.BoolValue, _Mapping]] = ...) -> None: ...

class LimitEnforcementOverride(_message.Message):
    __slots__ = ["limit", "mode"]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    limit: LimitField
    mode: EnforcementMode
    def __init__(self, limit: _Optional[_Union[LimitField, str]] = ..., mode: _Optional[_Union[EnforcementMode, str]] = ...) -> None: ...

class EntitlementEnforcementOverride(_message.Message):
    __slots__ = ["entitlement", "mode"]
    ENTITLEMENT_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    entitlement: EntitlementField
    mode: EnforcementMode
    def __init__(self, entitlement: _Optional[_Union[EntitlementField, str]] = ..., mode: _Optional[_Union[EnforcementMode, str]] = ...) -> None: ...

class EnforcementOverrides(_message.Message):
    __slots__ = ["limits", "entitlements"]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    ENTITLEMENTS_FIELD_NUMBER: _ClassVar[int]
    limits: _containers.RepeatedCompositeFieldContainer[LimitEnforcementOverride]
    entitlements: _containers.RepeatedCompositeFieldContainer[EntitlementEnforcementOverride]
    def __init__(self, limits: _Optional[_Iterable[_Union[LimitEnforcementOverride, _Mapping]]] = ..., entitlements: _Optional[_Iterable[_Union[EntitlementEnforcementOverride, _Mapping]]] = ...) -> None: ...
