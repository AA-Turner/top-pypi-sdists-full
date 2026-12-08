# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from unc.serialization.object_reflection import (
    NO_DEFAULT as NO_DEFAULT,
    DefaultFactory as DefaultFactory,
    DefaultValue as DefaultValue,
    NoDefault as NoDefault,
    ObjectField as ObjectField,
    ObjectFieldDefault as ObjectFieldDefault,
    ObjectInstance as ObjectInstance,
    dict_fields as dict_fields,
    get_object_fields as get_object_fields,
    is_hashable_value as is_hashable_value,
    is_object_instance as is_object_instance,
    is_object_type as is_object_type,
    is_struct_type as is_struct_type,
    iterate_fields as iterate_fields,
    replace_object as replace_object,
)
