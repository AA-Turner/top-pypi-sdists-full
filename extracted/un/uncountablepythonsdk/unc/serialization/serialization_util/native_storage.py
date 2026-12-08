import functools
from decimal import Decimal

import msgspec

from ..opaque_key import OpaqueKey
from ..serial_class import get_serial_class_data


@functools.lru_cache(maxsize=10000)
def is_storage_native_object_type(*, object_type: type) -> bool:
    return get_serial_class_data(object_type).storage_native


def _encode_opaque_key_for_storage(value: object) -> str:
    if isinstance(value, OpaqueKey):
        return str(value)
    raise NotImplementedError(f"cannot serialize {type(value)} for storage natively")


def serialize_object_for_storage_natively(object_value: object) -> object:
    return msgspec.to_builtins(
        object_value,
        builtin_types=(Decimal,),
        enc_hook=_encode_opaque_key_for_storage,
    )
