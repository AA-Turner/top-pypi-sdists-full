from __future__ import annotations

import dataclasses
from collections.abc import Callable
from enum import StrEnum
from typing import Any, Generic, TypeVar, cast

from .annotation import SerialBase, SerialInspector, SerialType

ClassT = TypeVar("ClassT")
FieldT = TypeVar("FieldT")

SERIAL_CLASS_DATA_ATTRIBUTE = "__unc_serial_data"


@dataclasses.dataclass(kw_only=True, frozen=True)
class ParseFallback(Generic[FieldT]):
    legacy_field: str
    get_convert: Callable[[], Callable[..., FieldT]]


@dataclasses.dataclass(kw_only=True, frozen=True, eq=True)
class _SerialClassData(SerialBase):
    unconverted_keys: set[str] = dataclasses.field(default_factory=set)
    unconverted_values: set[str] = dataclasses.field(default_factory=set)
    to_string_values: set[str] = dataclasses.field(default_factory=set)
    parse_require: set[str] = dataclasses.field(default_factory=set)
    emit_api_overrides: dict[str, str] = dataclasses.field(default_factory=dict)
    parse_fallbacks: dict[str, ParseFallback[Any]] = dataclasses.field(
        default_factory=dict
    )
    named_type_path: str | None = None
    storage_native_override: bool | None = None


EMPTY_SERIAL_CLASS_DATA = _SerialClassData()


def serial_class(
    *,
    unconverted_keys: set[str] | None = None,
    unconverted_values: set[str] | None = None,
    to_string_values: set[str] | None = None,
    parse_require: set[str] | None = None,
    emit_api_overrides: dict[str, str] | None = None,
    parse_fallbacks: dict[str, ParseFallback[Any]] | None = None,
    named_type_path: str | None = None,
    is_dynamic_allowed: bool = False,
    storage_native: bool | None = None,
) -> Callable[[ClassT], ClassT]:
    """
    An additional decorator to a dataclass or msgspec.Struct class that specifies
    serialization options.

    @param unconverted_keys
        The keys of these items will not be case converted (they will be
        left as-is)
    @param unconverted_values
        The values of these items (referred to by field name) will not undergo
        conversion beyond normal json serialization. They should generally
        contain only json compatible types, otherwise the resulting format is
        undefined.
    @param to_string_values
        For the values of these items (referred to by field name) to be strings.
        This is only useful for types where the string conversion makes sense,
        such as Decimal or int.
    @param parse_require
        This field is always required while parsing, even if it has a default in the definition.
        This allows supporting literal type defaults for Python instantiation, but
        requiring them for the API input.
    @param emit_api_overrides
        Maps Python field name -> the API JSON key used in serialization
        and parsing. Lets a property carry a specific, potentially non-
        standard, name on the API boundary; the Python field name and
        storage encoding are unaffected. Replaces the default camelCase
        conversion. Cannot be combined with `unconverted_keys` for the
        same field; doing so raises at parse and serialize time.
    @param parse_fallbacks
        Maps Python field name -> a legacy field that the parser reads when
        the input omits the field or sets it to null. The parser calls
        `get_convert` when it builds, so the converter can come from a module
        that is still loading when the decorator runs. The parser parses the
        legacy value with the type of the first parameter of the converter,
        and stores the result of the converter in the field. The legacy field
        is not part of the type, so serialization never writes it.
    @param named_type_path
        The type_spec type-path to this type. This applies only to named types.
    @param storage_native
        Every value this type can hold, including nested values, converts to
        its storage form with msgspec unchanged. Defaults to true for type_spec
        generated types (those with a named_type_path) and false otherwise;
        type_spec sets it to false for generated types that can hold arbitrary
        Python objects.
    """

    def decorate(orig_class: ClassT) -> ClassT:
        cast(Any, orig_class).__unc_serial_data = _SerialClassData(
            unconverted_keys=unconverted_keys or set(),
            unconverted_values=unconverted_values or set(),
            to_string_values=to_string_values or set(),
            parse_require=parse_require or set(),
            emit_api_overrides=emit_api_overrides or {},
            parse_fallbacks=parse_fallbacks or {},
            named_type_path=named_type_path,
            from_decorator=True,
            is_dynamic_allowed=is_dynamic_allowed,
            storage_native_override=storage_native,
        )
        return orig_class

    return decorate


class SerialClassDataInspector(SerialInspector[ClassT]):
    def __init__(
        self,
        parsed_type: type[ClassT],
        current: _SerialClassData,
    ) -> None:
        super().__init__(parsed_type, current)
        self.current = current

    def has_unconverted_key(self, key: str) -> bool:
        return key in self.current.unconverted_keys

    def has_unconverted_value(self, key: str) -> bool:
        return key in self.current.unconverted_values

    def has_to_string_value(self, key: str) -> bool:
        return key in self.current.to_string_values

    def has_parse_require(self, key: str) -> bool:
        return key in self.current.parse_require

    def get_emit_api_override(self, key: str) -> str | None:
        return self.current.emit_api_overrides.get(key)

    def get_parse_fallbacks(self) -> dict[str, ParseFallback[Any]]:
        return self.current.parse_fallbacks

    @property
    def storage_native(self) -> bool:
        if SERIAL_CLASS_DATA_ATTRIBUTE not in vars(self._parsed_type):
            return False
        if self.current.storage_native_override is not None:
            return self.current.storage_native_override
        return self.current.named_type_path is not None


def get_merged_serial_class_data(
    type_class: SerialType[Any],
) -> _SerialClassData | None:
    base_class_data = (
        cast(_SerialClassData, getattr(type_class, SERIAL_CLASS_DATA_ATTRIBUTE))
        if hasattr(type_class, SERIAL_CLASS_DATA_ATTRIBUTE)
        else None
    )
    if base_class_data is None:
        return None

    assert isinstance(type_class, type)

    # IMPROVE: We should cache this result on the type
    for base in type_class.__bases__:
        curr_base_class_data = get_merged_serial_class_data(base)
        if curr_base_class_data is not None:
            base_class_data = dataclasses.replace(
                base_class_data,
                unconverted_keys=base_class_data.unconverted_keys
                | curr_base_class_data.unconverted_keys,
                unconverted_values=base_class_data.unconverted_values
                | curr_base_class_data.unconverted_values,
                to_string_values=base_class_data.to_string_values
                | curr_base_class_data.to_string_values,
                parse_require=base_class_data.parse_require
                | curr_base_class_data.parse_require,
                emit_api_overrides={
                    **curr_base_class_data.emit_api_overrides,
                    **base_class_data.emit_api_overrides,
                },
                parse_fallbacks={
                    **curr_base_class_data.parse_fallbacks,
                    **base_class_data.parse_fallbacks,
                },
            )
    return base_class_data


def get_serial_class_data[ClassT](
    type_class: type[ClassT],
) -> SerialClassDataInspector[ClassT]:
    return SerialClassDataInspector(
        type_class, get_merged_serial_class_data(type_class) or EMPTY_SERIAL_CLASS_DATA
    )


@dataclasses.dataclass(kw_only=True)
class _SerialStringEnumData:
    labels: dict[str, str] = dataclasses.field(default_factory=dict)
    deprecated: set[str] = dataclasses.field(default_factory=set)


def serial_string_enum(
    *, labels: dict[str, str] | None = None, deprecated: set[str] | None = None
) -> Callable[[ClassT], ClassT]:
    """
    A decorator for enums to provide serialization data, including labels.
    """

    def decorate(orig_class: ClassT) -> ClassT:
        cast(Any, orig_class).__unc_serial_string_enum_data = _SerialStringEnumData(
            labels=labels or {}, deprecated=deprecated or set()
        )
        return orig_class

    return decorate


class SerialStringEnumInspector:
    def __init__(self, current: _SerialStringEnumData) -> None:
        self.current = current

    def get_label(self, value: str) -> str | None:
        return self.current.labels.get(value)

    def get_deprecated(self, value: str) -> bool:
        return value in self.current.deprecated


def get_serial_string_enum_data(type_class: type[StrEnum]) -> SerialStringEnumInspector:
    if not hasattr(type_class, "__unc_serial_string_enum_data"):
        return SerialStringEnumInspector(_SerialStringEnumData())
    current = getattr(type_class, "__unc_serial_string_enum_data")
    assert isinstance(current, _SerialStringEnumData)
    return SerialStringEnumInspector(current)
