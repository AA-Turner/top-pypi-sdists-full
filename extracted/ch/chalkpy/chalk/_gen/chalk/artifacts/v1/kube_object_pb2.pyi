from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from typing import ClassVar as _ClassVar

DESCRIPTOR: _descriptor.FileDescriptor

class KubeObjectKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    KUBE_OBJECT_KIND_UNSPECIFIED: _ClassVar[KubeObjectKind]
    KUBE_OBJECT_KIND_POD: _ClassVar[KubeObjectKind]
    KUBE_OBJECT_KIND_NODE: _ClassVar[KubeObjectKind]

KUBE_OBJECT_KIND_UNSPECIFIED: KubeObjectKind
KUBE_OBJECT_KIND_POD: KubeObjectKind
KUBE_OBJECT_KIND_NODE: KubeObjectKind
