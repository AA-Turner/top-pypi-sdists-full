from buf.validate import validate_pb2 as _validate_pb2
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TaintEffect(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    UNSPECIFIED: _ClassVar[TaintEffect]
    NO_SCHEDULE: _ClassVar[TaintEffect]
    PREFER_NO_SCHEDULE: _ClassVar[TaintEffect]
    NO_EXECUTE: _ClassVar[TaintEffect]

class NodeArchitecture(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    NODE_ARCHITECTURE_UNSPECIFIED: _ClassVar[NodeArchitecture]
    NODE_ARCHITECTURE_AMD64: _ClassVar[NodeArchitecture]
    NODE_ARCHITECTURE_ARM64: _ClassVar[NodeArchitecture]

class CapacityType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CAPACITY_TYPE_UNSPECIFIED: _ClassVar[CapacityType]
    CAPACITY_TYPE_ON_DEMAND: _ClassVar[CapacityType]
    CAPACITY_TYPE_SPOT: _ClassVar[CapacityType]
    CAPACITY_TYPE_RESERVED: _ClassVar[CapacityType]

class Cloud(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CLOUD_UNSPECIFIED: _ClassVar[Cloud]
    CLOUD_AWS: _ClassVar[Cloud]
    CLOUD_GCP: _ClassVar[Cloud]
    CLOUD_AZURE: _ClassVar[Cloud]
    CLOUD_METAL: _ClassVar[Cloud]
    CLOUD_OCI: _ClassVar[Cloud]
UNSPECIFIED: TaintEffect
NO_SCHEDULE: TaintEffect
PREFER_NO_SCHEDULE: TaintEffect
NO_EXECUTE: TaintEffect
NODE_ARCHITECTURE_UNSPECIFIED: NodeArchitecture
NODE_ARCHITECTURE_AMD64: NodeArchitecture
NODE_ARCHITECTURE_ARM64: NodeArchitecture
CAPACITY_TYPE_UNSPECIFIED: CapacityType
CAPACITY_TYPE_ON_DEMAND: CapacityType
CAPACITY_TYPE_SPOT: CapacityType
CAPACITY_TYPE_RESERVED: CapacityType
CLOUD_UNSPECIFIED: Cloud
CLOUD_AWS: Cloud
CLOUD_GCP: Cloud
CLOUD_AZURE: Cloud
CLOUD_METAL: Cloud
CLOUD_OCI: Cloud

class Taint(_message.Message):
    __slots__ = ["key", "value", "effect"]
    KEY_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    EFFECT_FIELD_NUMBER: _ClassVar[int]
    key: str
    value: str
    effect: TaintEffect
    def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ..., effect: _Optional[_Union[TaintEffect, str]] = ...) -> None: ...

class AWSVendor(_message.Message):
    __slots__ = ["account_id", "region", "backend_iam_role_arn", "worker_iam_role_arn"]
    ACCOUNT_ID_FIELD_NUMBER: _ClassVar[int]
    REGION_FIELD_NUMBER: _ClassVar[int]
    BACKEND_IAM_ROLE_ARN_FIELD_NUMBER: _ClassVar[int]
    WORKER_IAM_ROLE_ARN_FIELD_NUMBER: _ClassVar[int]
    account_id: str
    region: str
    backend_iam_role_arn: str
    worker_iam_role_arn: str
    def __init__(self, account_id: _Optional[str] = ..., region: _Optional[str] = ..., backend_iam_role_arn: _Optional[str] = ..., worker_iam_role_arn: _Optional[str] = ...) -> None: ...

class GCPVendor(_message.Message):
    __slots__ = ["project_id", "region", "backend_gsa_email", "worker_gsa_email"]
    PROJECT_ID_FIELD_NUMBER: _ClassVar[int]
    REGION_FIELD_NUMBER: _ClassVar[int]
    BACKEND_GSA_EMAIL_FIELD_NUMBER: _ClassVar[int]
    WORKER_GSA_EMAIL_FIELD_NUMBER: _ClassVar[int]
    project_id: str
    region: str
    backend_gsa_email: str
    worker_gsa_email: str
    def __init__(self, project_id: _Optional[str] = ..., region: _Optional[str] = ..., backend_gsa_email: _Optional[str] = ..., worker_gsa_email: _Optional[str] = ...) -> None: ...

class AzureVendor(_message.Message):
    __slots__ = ["subscription_id", "tenant_id", "resource_group", "backend_client_id", "worker_client_id", "log_analytics_workspace_id"]
    SUBSCRIPTION_ID_FIELD_NUMBER: _ClassVar[int]
    TENANT_ID_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    BACKEND_CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    WORKER_CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    LOG_ANALYTICS_WORKSPACE_ID_FIELD_NUMBER: _ClassVar[int]
    subscription_id: str
    tenant_id: str
    resource_group: str
    backend_client_id: str
    worker_client_id: str
    log_analytics_workspace_id: str
    def __init__(self, subscription_id: _Optional[str] = ..., tenant_id: _Optional[str] = ..., resource_group: _Optional[str] = ..., backend_client_id: _Optional[str] = ..., worker_client_id: _Optional[str] = ..., log_analytics_workspace_id: _Optional[str] = ...) -> None: ...

class MetalVendor(_message.Message):
    __slots__ = ["storage_credentials_secret_name", "storage_credentials_secret_namespace"]
    STORAGE_CREDENTIALS_SECRET_NAME_FIELD_NUMBER: _ClassVar[int]
    STORAGE_CREDENTIALS_SECRET_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    storage_credentials_secret_name: str
    storage_credentials_secret_namespace: str
    def __init__(self, storage_credentials_secret_name: _Optional[str] = ..., storage_credentials_secret_namespace: _Optional[str] = ...) -> None: ...

class OCIVendor(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...
