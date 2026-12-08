"""
Types that type_spec will use in the emitted files.
"""

import datetime as dt
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import TYPE_CHECKING, Annotated, Any

from unc.serialization import UnknownBrand as UnknownBrand

# Decimal/datetime are included as this list includes JSON serializable objects
# It is preferred to use ExtJsonScalar and leave JsonScalar as deprecated, as
# a type that we intend on migrating.
JsonScalar = str | float | bool | Decimal | None | dt.datetime | dt.date
ExtJsonScalar = JsonScalar

# PureJsonScalar/PureJsonValue should be used in places where the type
# is expected to already serialized and not expecting any high-order types.
# this type is fully representable in the JSON format, and in JavaScript
PureJsonScalar = str | float | bool | None

# Regular expressions for identifying ref names and IDs. Ref names should be
# using this regular expression as a constriant in the database.
REF_NAME_REGEX = r"^[a-zA-Z0-9_/-]+$"
REF_NAME_STRICT_REGEX_STRING = "^[a-zA-Z_][a-zA-Z0-9_]*$"
REF_NAME_STRICT_REGEX = rf"{REF_NAME_STRICT_REGEX_STRING}"
# Ids matching a strict integer number are converted to integers
ID_REGEX = r"-?[1-9][0-9]{0,20}"


if TYPE_CHECKING:
    JsonValue = JsonScalar | Mapping[str, "JsonValue"] | Sequence["JsonValue"]
    ExtJsonValue = JsonValue
    PureJsonValue = (
        PureJsonScalar | Mapping[str, "PureJsonValue"] | Sequence["PureJsonValue"]
    )
else:
    JsonValue = JsonScalar | dict[str, Any] | list[Any]
    ExtJsonValue = JsonValue
    PureJsonValue = PureJsonScalar | dict[str, Any] | list[Any]

Unknown = Annotated[object, UnknownBrand]
ObjectId = int


def is_pure_json_value(value: ExtJsonValue) -> bool:
    """
    Checks if the runtime type of value is a PureJsonValue.
    """
    if value is None:
        return True
    if isinstance(value, (int, float, bool, str)):
        return True

    if isinstance(value, list):
        return all(is_pure_json_value(item) for item in value)

    if isinstance(value, dict):
        return all(
            is_pure_json_value(key) and is_pure_json_value(item)
            for key, item in value.items()
        )

    return False
