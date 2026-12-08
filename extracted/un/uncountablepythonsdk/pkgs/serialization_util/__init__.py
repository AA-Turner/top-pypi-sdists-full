# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
# CLOSED MODULE
from unc.serialization.serialization_util import (
    JsonValue as JsonValue,
    convert_decimals_to_strings as convert_decimals_to_strings,
    convert_dict_to_snake_case as convert_dict_to_snake_case,
    dict_fields as dict_fields,
    iterate_fields as iterate_fields,
    serialize_for_api as serialize_for_api,
    serialize_for_api_encoding_reusing_input as serialize_for_api_encoding_reusing_input,
    serialize_for_source_encoding as serialize_for_source_encoding,
    serialize_for_storage as serialize_for_storage,
    serialize_for_storage_dict as serialize_for_storage_dict,
)
