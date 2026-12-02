from buf.validate import validate_pb2 as _validate_pb2
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ObjectStoreRef(_message.Message):
    __slots__ = ["uri", "endpoint"]
    URI_FIELD_NUMBER: _ClassVar[int]
    ENDPOINT_FIELD_NUMBER: _ClassVar[int]
    uri: str
    endpoint: str
    def __init__(self, uri: _Optional[str] = ..., endpoint: _Optional[str] = ...) -> None: ...

class SecretStore(_message.Message):
    __slots__ = ["type", "locator"]
    class SecretStoreType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = []
        SECRET_STORE_TYPE_UNSPECIFIED: _ClassVar[SecretStore.SecretStoreType]
        SECRET_STORE_TYPE_AWS_SECRETS_MANAGER: _ClassVar[SecretStore.SecretStoreType]
        SECRET_STORE_TYPE_GCP_SECRET_MANAGER: _ClassVar[SecretStore.SecretStoreType]
        SECRET_STORE_TYPE_AZURE_KEY_VAULT: _ClassVar[SecretStore.SecretStoreType]
        SECRET_STORE_TYPE_KUBERNETES: _ClassVar[SecretStore.SecretStoreType]
        SECRET_STORE_TYPE_VAULT: _ClassVar[SecretStore.SecretStoreType]
        SECRET_STORE_TYPE_OCI_VAULT: _ClassVar[SecretStore.SecretStoreType]
    SECRET_STORE_TYPE_UNSPECIFIED: SecretStore.SecretStoreType
    SECRET_STORE_TYPE_AWS_SECRETS_MANAGER: SecretStore.SecretStoreType
    SECRET_STORE_TYPE_GCP_SECRET_MANAGER: SecretStore.SecretStoreType
    SECRET_STORE_TYPE_AZURE_KEY_VAULT: SecretStore.SecretStoreType
    SECRET_STORE_TYPE_KUBERNETES: SecretStore.SecretStoreType
    SECRET_STORE_TYPE_VAULT: SecretStore.SecretStoreType
    SECRET_STORE_TYPE_OCI_VAULT: SecretStore.SecretStoreType
    TYPE_FIELD_NUMBER: _ClassVar[int]
    LOCATOR_FIELD_NUMBER: _ClassVar[int]
    type: SecretStore.SecretStoreType
    locator: str
    def __init__(self, type: _Optional[_Union[SecretStore.SecretStoreType, str]] = ..., locator: _Optional[str] = ...) -> None: ...

class ImageRegistry(_message.Message):
    __slots__ = ["locator"]
    LOCATOR_FIELD_NUMBER: _ClassVar[int]
    locator: str
    def __init__(self, locator: _Optional[str] = ...) -> None: ...

class ClusterPoolConfig(_message.Message):
    __slots__ = ["object_store_ref", "secret_store", "image_registry"]
    OBJECT_STORE_REF_FIELD_NUMBER: _ClassVar[int]
    SECRET_STORE_FIELD_NUMBER: _ClassVar[int]
    IMAGE_REGISTRY_FIELD_NUMBER: _ClassVar[int]
    object_store_ref: ObjectStoreRef
    secret_store: SecretStore
    image_registry: ImageRegistry
    def __init__(self, object_store_ref: _Optional[_Union[ObjectStoreRef, _Mapping]] = ..., secret_store: _Optional[_Union[SecretStore, _Mapping]] = ..., image_registry: _Optional[_Union[ImageRegistry, _Mapping]] = ...) -> None: ...
