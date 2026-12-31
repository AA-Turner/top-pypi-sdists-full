from __future__ import annotations

import dataclasses
import datetime as dt
import functools
import math
import types
import typing
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from enum import Enum

import dateutil.parser
import msgspec

from unc.serialization.missing_sentry import MISSING_SENTRY, MissingSentryType
from unc.serialization.object_reflection import (
    DefaultFactory,
    DefaultValue,
    NoDefault,
    ObjectField,
    get_object_fields,
    is_object_instance,
    is_object_type,
)
from unc.serialization.opaque_key import OpaqueKey
from unc.serialization.serial_class import (
    SerialClassDataInspector,
    get_serial_class_data,
)
from unc.serialization.serial_union import get_serial_union_data
from unc.serialization.unknown import UnknownBrand

from .case_convert import camel_to_snake_case, snake_to_camel_case
from .field_name_resolution import resolve_serialized_field_name
from .parse_fallback import ObjectParseFallback, parse_fallback_legacy_type
from .parser_cache import AliasParserCacheKey
from .parser_error import (
    ExpectedUnion,
    ParserEnumError,
    ParserError,
    ParserExpectedObjectError,
    ParserExtraFieldsError,
    ParserTypeError,
    ParserUnionExpectedObjectError,
    ParserUnionMissingDiscriminantError,
    ParserUnionUnknownDiscriminantError,
)
from .parser_function_type import ParserFunction
from .parser_options import ParserContext
from .type_predicates import (
    is_missing,
    is_namedtuple_type,
    is_optional,
    is_string_enum_class,
)

T = typing.TypeVar("T")

_MAX_NAMED_UNKNOWN_KEYS = 5


class _ResolvedObjectType(msgspec.Struct, kw_only=True):
    object_type: type
    type_var_map: dict[typing.TypeVar, type]


class _TypedObjectField(msgspec.Struct, kw_only=True, frozen=True):
    field: ObjectField
    field_type: type


@dataclasses.dataclass(kw_only=True, frozen=True, slots=True)
class _BuiltFieldParser:
    typed_field: _TypedObjectField
    parse: ParserFunction[typing.Any]


@dataclasses.dataclass(kw_only=True, frozen=True, slots=True)
class _ObjectFieldParser:
    field_name: str
    serialized_name: str
    parse: ParserFunction[typing.Any]
    resolve_missing: typing.Callable[[], object]
    null_default: typing.Callable[[], object] | None
    parse_fallback: ObjectParseFallback | None


def _has_field_default(field: ObjectField) -> bool:
    match field.default:
        case DefaultValue(value=value):
            return not isinstance(value, MissingSentryType)
        case DefaultFactory():
            return True
        case NoDefault():
            return False


def _get_field_default(field: ObjectField) -> object:
    match field.default:
        case DefaultValue(value=value):
            return value
        case DefaultFactory(factory=factory):
            return factory()
        case NoDefault():
            raise AssertionError(f"Field {field.name} has no default")


def _identity_parser(value: typing.Any) -> typing.Any:
    return value


def _raise_missing_field(*, reason: str, field_name: str) -> typing.NoReturn:
    raise ParserError(reason, field_name=field_name)


def _format_unknown_keys_hint(
    *,
    value: Mapping[object, object],
    allowed_field_names: set[str],
) -> str:
    unknown_keys = sorted(str(key) for key in value if key not in allowed_field_names)
    if len(unknown_keys) == 0:
        return ""
    named_keys = ", ".join(unknown_keys[:_MAX_NAMED_UNKNOWN_KEYS])
    omitted_key_count = len(unknown_keys) - _MAX_NAMED_UNKNOWN_KEYS
    if omitted_key_count <= 0:
        return f"; unknown keys: {named_keys}"
    return f"; unknown keys: {named_keys} and {omitted_key_count} more"


def _build_missing_field_resolver(
    *,
    field: ObjectField,
    field_type: type[typing.Any],
    serial_class_data: SerialClassDataInspector[typing.Any],
) -> typing.Callable[[], object]:
    if serial_class_data.has_parse_require(field.name):
        return functools.partial(
            _raise_missing_field,
            reason="missing-required-field",
            field_name=field.name,
        )
    missing_field_default = _build_missing_field_default(
        field=field, field_type=field_type
    )
    if missing_field_default is not None:
        return missing_field_default
    return functools.partial(
        _raise_missing_field,
        reason="missing-value-for-field",
        field_name=field.name,
    )


def _build_missing_field_default(
    *,
    field: ObjectField,
    field_type: type,
) -> typing.Callable[[], object] | None:
    if _has_field_default(field):
        return functools.partial(_get_field_default, field)
    if is_missing(field_type):
        return lambda: MISSING_SENTRY
    if is_optional(field_type):
        # Backwards compatibility to object types that didn't set a default value
        # IMPROVE: should we deprecate this?
        return lambda: None
    if field_type is bool:
        # Backwards compatibility to object types that didn't set a default value
        return lambda: False
    return None


def _build_null_field_default(
    *,
    field: ObjectField,
    field_type: type[typing.Any],
    serial_class_data: SerialClassDataInspector[typing.Any],
) -> typing.Callable[[], object] | None:
    if (
        is_optional(field_type)
        or not _has_field_default(field)
        or serial_class_data.has_parse_require(field.name)
    ):
        return None
    return functools.partial(_get_field_default, field)


def _invoke_tuple_parsers[T](
    tuple_type: type[T],
    arg_parsers: typing.Sequence[typing.Callable[[typing.Any], object]],
    has_ellipsis: bool,
    value: typing.Any,
) -> T:
    if has_ellipsis:
        assert len(arg_parsers) == 1
        arg_parser = arg_parsers[0]
        output = (arg_parser(subvalue) for subvalue in value)
    else:
        assert len(value) == len(arg_parsers)
        output = (
            arg_parser(subvalue) for arg_parser, subvalue in zip(arg_parsers, value)
        )

    return typing.cast(T, tuple(output))


def _invoke_fallback_parsers[T](
    original_type: type[T] | types.UnionType,
    arg_parsers: typing.Sequence[typing.Callable[[typing.Any], T]],
    value: typing.Any,
) -> T:
    exceptions = []

    try:
        for parser in arg_parsers:
            if parser is NONE_IDENTITY_PARSER and value is not None:
                continue
            try:
                return parser(value)
            except Exception as e:
                exceptions.append(e)
                continue
        raise ParserError(
            f"Unhandled value {value} cannot be cast to a member of {original_type}",
            value=value,
            expected_type=original_type,
        ) from ExceptionGroup("Fallback Parser Exception", exceptions)
    finally:
        del exceptions


def _invoke_membership_parser[T](
    expected_values: set[T],
    value: typing.Any,
) -> T:
    """
    Look for the expected_value that matches the provided value. We return the expected_value
    since it may not be the same type as the input (for example, with an enum)
    """
    for test_value in expected_values:
        if value == test_value:
            return test_value

    raise ParserError(
        f"Expected value from {expected_values} but got value {value}", value=value
    )


# Uses `is` to compare
def _build_identity_parser[T](
    identity_value: T,
) -> ParserFunction[T]:
    def parse(value: typing.Any) -> T:
        if value is identity_value:
            return identity_value
        raise ParserError(
            f"Expected value {identity_value} (type: {type(identity_value)}) but got value {value} (type: {type(value)})",
            value=value,
            expected_type=type(identity_value),
        )

    return parse


NONE_IDENTITY_PARSER = _build_identity_parser(None)


def _get_union_member_field_names(
    *,
    member_types: dict[str, type],
    discriminator_raw: str,
    context: ParserContext,
) -> dict[str, list[str]]:
    member_field_names: dict[str, list[str]] = {}
    for key in sorted(member_types):
        object_type = typing.get_origin(member_types[key]) or member_types[key]
        serial_class_data = get_serial_class_data(object_type)
        member_field_names[key] = [
            resolve_serialized_field_name(
                serial_class_data=serial_class_data,
                field_name=field.name,
                source_encoding=context.options.encoding,
            )
            for field in get_object_fields(object_type=object_type)
            if field.name != discriminator_raw
        ]
    return member_field_names


def _build_parser_discriminated_union[T](
    context: ParserContext,
    discriminator_raw: str,
    discriminator_map: dict[str, ParserFunction[T]],
    *,
    member_types: dict[str, type],
) -> ParserFunction[T]:
    discriminator = (
        snake_to_camel_case(discriminator_raw)
        if context.options.is_api_encoding
        else discriminator_raw
    )

    expected_union = ExpectedUnion(
        discriminator=discriminator,
        member_field_names=_get_union_member_field_names(
            member_types=member_types,
            discriminator_raw=discriminator_raw,
            context=context,
        ),
    )

    def parse(value: typing.Any) -> typing.Any:
        if context.options.allow_direct_type and is_object_instance(value=value):
            discriminant = getattr(value, discriminator)
        elif isinstance(value, Mapping):
            discriminant = value.get(discriminator)
        else:
            raise ParserUnionExpectedObjectError(
                value=value, expected_union=expected_union
            )
        if discriminant is None:
            raise ParserUnionMissingDiscriminantError(expected_union=expected_union)
        if not isinstance(discriminant, str):
            raise ParserError("union-discriminant-is-not-string", value=discriminant)
        parser = discriminator_map.get(discriminant)
        if parser is None:
            raise ParserUnionUnknownDiscriminantError(
                discriminant=discriminant, expected_union=expected_union
            )
        return parser(value)

    return parse


def _substitute_type_vars(
    *,
    type_arg: typing.Any,
    type_var_map: dict[typing.TypeVar, type],
) -> typing.Any:
    if isinstance(type_arg, typing.TypeVar):
        return type_var_map.get(type_arg, type_arg)
    if typing.get_origin(type_arg) is None:
        return type_arg
    nested_type_vars = getattr(type_arg, "__parameters__", ())
    if not any(type_var in type_var_map for type_var in nested_type_vars):
        return type_arg
    return type_arg[
        tuple(type_var_map.get(type_var, type_var) for type_var in nested_type_vars)
    ]


def _resolve_base_type_vars(
    *,
    cls: type,
    type_var_map: dict[typing.TypeVar, type],
) -> None:
    """Recursively resolve TypeVars from all base classes."""
    for base in getattr(cls, "__orig_bases__", cls.__bases__):
        base_origin = typing.get_origin(base)

        # Skip typing.Generic marker
        if base_origin is typing.Generic:
            continue

        base_args = typing.get_args(base)
        if base_origin is None:
            continue

        # Map base class TypeVars
        base_params = getattr(base_origin, "__parameters__", ())
        for base_param, base_arg in zip(base_params, base_args, strict=True):
            resolved_new_type = _substitute_type_vars(
                type_arg=base_arg, type_var_map=type_var_map
            )
            if base_param in type_var_map:
                existing_type = type_var_map[base_param]

                assert existing_type == resolved_new_type, (
                    f"Conflicting generic type variable mapping detected: "
                    f"TypeVar {base_param} is already mapped to {existing_type}, "
                    f"but attempting to remap to {resolved_new_type}. "
                )
            else:
                type_var_map[base_param] = resolved_new_type

        # Recurse into base's bases
        if is_object_type(object_type=base_origin):
            _resolve_base_type_vars(
                cls=base_origin,
                type_var_map=type_var_map,
            )


def _resolve_object_type(
    *,
    parsed_type: object,
    type_var_map: dict[typing.TypeVar, type],
) -> _ResolvedObjectType | None:
    if isinstance(parsed_type, type) and is_object_type(object_type=parsed_type):
        object_merged_map: dict[typing.TypeVar, type] = {}
        _resolve_base_type_vars(cls=parsed_type, type_var_map=object_merged_map)
        return _ResolvedObjectType(
            object_type=parsed_type, type_var_map=object_merged_map
        )

    origin = typing.get_origin(parsed_type)
    if not (isinstance(origin, type) and is_object_type(object_type=origin)):
        return None

    # Build local TypeVar map
    merged_map: dict[typing.TypeVar, type] = {
        **type_var_map,
        **{
            param: _substitute_type_vars(
                type_arg=type_argument, type_var_map=type_var_map
            )
            for param, type_argument in zip(
                getattr(origin, "__parameters__", ()),
                typing.get_args(parsed_type),
                strict=True,
            )
        },
    }

    # Resolve base class TypeVars
    _resolve_base_type_vars(
        cls=origin,
        type_var_map=merged_map,
    )

    return _ResolvedObjectType(object_type=origin, type_var_map=merged_map)


def _get_typed_object_fields(
    *,
    object_type: type,
    type_var_map: dict[typing.TypeVar, type],
) -> list[_TypedObjectField]:
    type_hints = typing.get_type_hints(object_type, include_extras=True)
    typed_fields: list[_TypedObjectField] = []
    for field in get_object_fields(object_type=object_type):
        field_type_hint = type_hints[field.name]
        if isinstance(field_type_hint, typing.TypeVar):
            field_type_hint = type_var_map[field_type_hint]
        typed_fields.append(_TypedObjectField(field=field, field_type=field_type_hint))
    return typed_fields


def _build_parser_for_type_alias(
    alias: typing.TypeAliasType,
    alias_args: tuple[typing.Any, ...],
    context: ParserContext,
    type_var_map: dict[typing.TypeVar, type],
) -> ParserFunction[T]:
    """
    Resolve a PEP 695 ``type X[T] = ...`` alias into a parser by unwrapping
    ``alias.__value__`` and threading ``alias_args`` through ``type_var_map``
    so TypeVars inside the alias body resolve correctly downstream.

    ``alias_args`` is empty for the bare alias and the concrete type arguments
    for a subscripted alias (e.g. ``X[int]``).
    """
    merged_alias_map: dict[typing.TypeVar, type] = dict(type_var_map)
    bound_arguments: list[typing.Hashable] = []
    for param, arg in zip(alias.__type_params__, alias_args, strict=True):
        assert isinstance(param, typing.TypeVar), (
            f"PEP 695 alias parameter {param!r} is not a TypeVar"
        )
        bound_argument = _substitute_type_vars(type_arg=arg, type_var_map=type_var_map)
        merged_alias_map[param] = bound_argument
        bound_arguments.append(bound_argument)

    cache_key: AliasParserCacheKey = (alias, tuple(bound_arguments))
    cur_parser = context.cache.get(cache_key)
    if cur_parser is not None:
        return cur_parser

    body_parser: list[ParserFunction[object]] = []

    def parse(value: object) -> object:
        return body_parser[0](value)

    context.cache.put(cache_key, parse)
    built_parser = build_parser_inner(alias.__value__, context, merged_alias_map)
    body_parser.append(built_parser)
    context.cache.put(cache_key, built_parser)
    return built_parser


def _build_parser_for_dict(
    *,
    key_type: typing.Any,
    value_type: typing.Any,
    context: ParserContext,
    type_var_map: dict[typing.TypeVar, type],
) -> ParserFunction[T]:
    k_inner_parser = build_parser_inner(
        key_type,
        context,
        type_var_map,
    )

    # enum keys and OpaqueData's would also have string value types,
    # but their explicit type is not a string, thus shouldn't be converted
    should_convert_camel = key_type is str and context.options.is_api_encoding

    def key_parser(value: typing.Any) -> object:
        inner = k_inner_parser(value)
        if should_convert_camel and isinstance(inner, str):
            return camel_to_snake_case(value)
        return inner

    v_parser = build_parser_inner(value_type, context, type_var_map)

    def parse_dict(value: typing.Any) -> typing.Any:
        return {key_parser(k): v_parser(v) for k, v in value.items()}

    return parse_dict


def _build_parser_for_collection[T](
    *,
    parsed_type: type[T]
    | typing.TypeVar
    | typing.TypeAliasType
    | typing.NewType
    | types.UnionType,
    origin: type,
    type_args: tuple[typing.Any, ...],
    context: ParserContext,
    type_var_map: dict[typing.TypeVar, type],
) -> ParserFunction[T]:
    if len(type_args) != 1:
        raise ParserError(
            "List types only support one argument", expected_type=parsed_type
        )
    arg_parser = build_parser_inner(type_args[0], context, type_var_map)

    def parse(value: typing.Any) -> typing.Any:
        if not isinstance(value, list):
            raise ParserError(
                "value is not a list", value=value, expected_type=parsed_type
            )
        elements: list[object] = []
        for index, element in enumerate(value):
            try:
                elements.append(arg_parser(element))
            except Exception as error:
                raise ParserError(
                    f"Failed to parse element at index {index}", value=element
                ) from error
        if origin is list:
            return elements
        return origin(elements)

    return parse


# first parse ints to decimal to allow scientific notation and decimals
# e.g. (1) 1e4 => 1000, (2) 3.0 => 3
def _parse_int(value: typing.Any) -> int:
    if type(value) is int:
        return value
    if isinstance(value, str):
        assert "_" not in value, "numbers with underscores not considered integers"

    dec_value = Decimal(value)
    int_value = int(dec_value)
    assert int_value == dec_value, (
        f"value ({value}) cannot be parsed to int without discarding precision"
    )
    return int_value


def _parse_str(value: typing.Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (Decimal, float, int)):
        return str(value)
    raise ParserError(
        f"Invalid string value: {type(value)}: {value}",
        value=value,
        expected_type=str,
    )


def _parse_bool(value: typing.Any) -> bool:
    if isinstance(value, bool):
        return value
    raise ParserError(
        f"Invalid bool value: {type(value)}: {value}",
        value=value,
        expected_type=bool,
    )


def build_parser_inner[T](
    parsed_type: type[T]
    | typing.TypeVar
    | typing.TypeAliasType
    | typing.NewType
    | types.UnionType,
    context: ParserContext,
    type_var_map: dict[typing.TypeVar, type],
) -> ParserFunction[T]:
    """
    IMPROVE: We can now cache at this level, to avoid producing redundant
    internal parsers.
    """
    if isinstance(parsed_type, typing.TypeVar):
        return build_parser_inner(type_var_map[parsed_type], context, type_var_map)

    if isinstance(parsed_type, typing.NewType):
        return build_parser_inner(parsed_type.__supertype__, context, type_var_map)

    if isinstance(parsed_type, typing.TypeAliasType):
        return _build_parser_for_type_alias(parsed_type, (), context, type_var_map)
    alias_origin = typing.get_origin(parsed_type)
    if isinstance(alias_origin, typing.TypeAliasType):
        return _build_parser_for_type_alias(
            alias_origin, typing.get_args(parsed_type), context, type_var_map
        )

    serial_union = get_serial_union_data(parsed_type)
    if serial_union is not None:
        discriminator = serial_union.discriminator
        discriminator_map = serial_union.discriminator_map
        if discriminator is None or discriminator_map is None:
            # fallback to standard union parsing
            parsed_type = serial_union.get_union_underlying()
        else:
            return _build_parser_discriminated_union(
                context,
                discriminator,
                {
                    key: build_parser_inner(value, context, type_var_map)
                    for key, value in discriminator_map.items()
                },
                member_types=discriminator_map,
            )

    resolved_object = _resolve_object_type(
        parsed_type=parsed_type, type_var_map=type_var_map
    )
    if resolved_object is not None:
        return _build_parser_object(
            parsed_type=resolved_object.object_type,
            context=context,
            type_var_map=resolved_object.type_var_map,
        )

    origin = typing.get_origin(parsed_type)
    type_args = typing.get_args(parsed_type)

    # namedtuple support
    if is_namedtuple_type(parsed_type):
        assert not isinstance(parsed_type, types.UnionType)
        type_hints = typing.get_type_hints(parsed_type)
        field_parsers = [
            (
                field_name,
                build_parser_inner(type_hints[field_name], context, type_var_map),
            )
            for field_name in parsed_type.__annotations__
        ]
        return lambda value: parsed_type(**{
            field_name: field_parser(
                value.get(
                    snake_to_camel_case(field_name)
                    if context.options.is_api_encoding
                    else field_name
                )
            )
            for field_name, field_parser in field_parsers
        })

    # IMPROVE: unclear why we need == here
    if parsed_type == type(None):  # ruff: ignore[type-comparison]
        # Need to convince type checker that parsed_type is type(None)
        return typing.cast(ParserFunction[T], NONE_IDENTITY_PARSER)

    if origin is tuple:
        assert not isinstance(parsed_type, types.UnionType)
        args = typing.get_args(parsed_type)
        element_parsers: list[typing.Callable[[typing.Any], object]] = []
        has_ellipsis = False
        for arg in args:
            assert not has_ellipsis
            if arg is Ellipsis:
                assert len(element_parsers) == 1
                has_ellipsis = True
            else:
                element_parsers.append(build_parser_inner(arg, context, type_var_map))
        return lambda value: _invoke_tuple_parsers(
            parsed_type, element_parsers, has_ellipsis, value
        )

    if origin is typing.Union or isinstance(parsed_type, types.UnionType):
        args = typing.get_args(parsed_type)
        sorted_args = sorted(
            args,
            key=lambda subtype: 0 if subtype == type(None) else 1,  # ruff: ignore[type-comparison]
        )
        arg_parsers = [
            build_parser_inner(arg, context, type_var_map) for arg in sorted_args
        ]
        return lambda value: _invoke_fallback_parsers(parsed_type, arg_parsers, value)

    if parsed_type is typing.Any:
        return lambda value: value

    if origin in (list, set):
        return _build_parser_for_collection(
            parsed_type=parsed_type,
            origin=origin,
            type_args=type_args,
            context=context,
            type_var_map=type_var_map,
        )

    if origin is dict:
        args = typing.get_args(parsed_type)
        if len(args) != 2:
            raise ParserError(
                "Dict types only support two arguments for now",
                expected_type=parsed_type,
            )
        key_type, value_type = args
        return _build_parser_for_dict(
            key_type=key_type,
            value_type=value_type,
            context=context,
            type_var_map=type_var_map,
        )

    if origin == typing.Literal:
        valid_values: set[T] = set(typing.get_args(parsed_type))
        return lambda value: _invoke_membership_parser(valid_values, value)

    if parsed_type is int:
        return _parse_int  # type: ignore[return-value]

    if parsed_type is dt.datetime:

        def parse_datetime(value: typing.Any) -> dt.datetime:
            if context.options.allow_direct_type and isinstance(value, dt.datetime):
                return value
            return dateutil.parser.isoparse(value)

        return parse_datetime  # type: ignore[return-value]

    if parsed_type is date:

        def parse_date(value: typing.Any) -> date:
            if context.options.allow_direct_type and isinstance(value, date):
                if isinstance(value, dt.datetime):
                    assert value.time() == dt.time.min
                    return value.date()
                return value
            return date.fromisoformat(value)

        return parse_date  # type: ignore[return-value]

    # MyPy: It's unclear why `parsed_type in (str, OpaqueKey)` is flagged as invalid
    # Thus an or statement is used instead, which isn't flagged as invalid.
    if parsed_type is str or parsed_type is OpaqueKey:
        return _parse_str  # type: ignore[return-value]

    if parsed_type in (float, Decimal):
        numeric_type: type[Decimal | float] = (
            Decimal if parsed_type is Decimal else float
        )

        def parse_as_numeric_type(value: typing.Any) -> Decimal | float:
            numeric_value = numeric_type(value)
            if math.isnan(numeric_value):
                raise ParserError(
                    f"Invalid numeric value: {numeric_value}",
                    value=numeric_value,
                    expected_type=parsed_type,
                )

            return numeric_value

        return parse_as_numeric_type  # type: ignore[return-value]

    if parsed_type is dict:
        return lambda value: parsed_type(value)  # type: ignore[call-arg]

    if parsed_type is bool:
        return _parse_bool  # type: ignore[return-value]

    if is_string_enum_class(parsed_type):
        assert issubclass(parsed_type, Enum)
        enum_values: set[str] = set(member.value for member in parsed_type)

        def parse_enum(value: typing.Any) -> T:
            if not isinstance(value, str) or value not in enum_values:
                raise ParserEnumError(
                    value=value,
                    enum_type=parsed_type,
                    valid_values=enum_values,
                )
            return parsed_type(value)

        return parse_enum

    if parsed_type is MissingSentryType:

        def error(value: typing.Any) -> T:
            raise ParserError("Missing type cannot be parsed directly")

        return error

    if typing.get_origin(parsed_type) is typing.Annotated and typing.get_args(
        parsed_type
    ) == (object, UnknownBrand):
        raise ParserTypeError("Cannot build parser for unknown type")

    # Check last for generic annotated types and process them unwrapped
    # this must be last, since some of the expected types, like Unions,
    # will also be annotated, but have a special form
    if typing.get_origin(parsed_type) is typing.Annotated:
        return build_parser_inner(
            typing.get_args(parsed_type)[0],
            context,
            type_var_map,
        )

    raise ParserError(
        f"Unhandled type {parsed_type}/{origin}", expected_type=parsed_type
    )


# Take in map of parameter name to materialized type
def _build_parser_object[ObjectT](
    *,
    parsed_type: type[ObjectT],
    context: ParserContext,
    type_var_map: dict[typing.TypeVar, type],
) -> ParserFunction[ObjectT]:
    """
    Use the cache so that recursion involving object types is supported. This
    requires the build order is a bit inverted: the object parser is added
    to the cache prior to building its field parsers.
    """
    type_params = getattr(parsed_type, "__parameters__", None)
    cache_key: typing.Any = parsed_type
    if type_params is not None and type_var_map:
        # WARNING: Do not widen this back to the whole `type_var_map`. Only a class's
        # own parameters can appear in its field annotations, so only their bindings
        # distinguish one instantiation's parser from another; the map additionally
        # carries every enclosing generic's TypeVars, which are irrelevant here.
        #
        # Widening it does not merely lose cache hits. Each generic class declares its
        # own TypeVar, so a set of mutually recursive generics contributes a distinct
        # one per level as the build descends. Keyed on the whole map, no key ever
        # repeats, nothing is ever reused, and parser construction grows exponentially
        # in the number of participating generics rather than terminating.
        cache_key = (
            parsed_type,
            tuple(
                (param, type_var_map[param])
                for param in type_params
                if param in type_var_map
            ),
        )

    cur_parser = context.cache.get(cache_key)
    if cur_parser is not None:
        return cur_parser

    typed_fields = _get_typed_object_fields(
        object_type=parsed_type, type_var_map=type_var_map
    )
    object_field_parsers: list[_ObjectFieldParser] = []

    serial_class_data = get_serial_class_data(parsed_type)
    static_allowed_field_names: set[str] = set()

    def parse(value: typing.Any) -> typing.Any:
        # Use an exact type match to prevent base/derived class mismatches
        if context.options.allow_direct_type and type(value) is parsed_type:
            return value
        if len(object_field_parsers) > 0 and not isinstance(value, (dict, Mapping)):
            raise ParserExpectedObjectError(
                value=value,
                expected_type=parsed_type,
            )

        data: dict[typing.Any, typing.Any] = {}
        for field_parser in object_field_parsers:
            field_raw_value = None
            try:
                field_raw_value = value.get(
                    field_parser.serialized_name,
                    dataclasses.MISSING,
                )
                parse_fallback = field_parser.parse_fallback
                field_value: typing.Any
                if parse_fallback is not None and parse_fallback.applies(
                    value=value, field_raw_value=field_raw_value
                ):
                    field_value = parse_fallback.parse(value)
                elif field_raw_value is dataclasses.MISSING:
                    field_value = field_parser.resolve_missing()
                elif field_raw_value is None and field_parser.null_default is not None:
                    field_value = field_parser.null_default()
                else:
                    field_value = field_parser.parse(field_raw_value)

                data[field_parser.field_name] = field_value

            except Exception as e:
                error_message = f"unable-to-parse-field:{field_parser.serialized_name}"
                if field_raw_value is dataclasses.MISSING:
                    error_message += _format_unknown_keys_hint(
                        value=value, allowed_field_names=static_allowed_field_names
                    )
                raise ParserError(
                    error_message,
                    field_name=field_parser.field_name,
                    value=field_raw_value,
                ) from e

        if context.options.strict_property_parsing:
            passed_field_names = set(value.keys())
            disallowed_field_names = passed_field_names.difference(
                static_allowed_field_names
            )
            if len(disallowed_field_names) > 0:
                raise ParserExtraFieldsError(
                    disallowed_field_names, allowed_fields=static_allowed_field_names
                )

        return parsed_type(**data)

    # Add to cache before building inner types, to support recursion
    parser_function = parse
    context.cache.put(cache_key, parser_function)

    built_field_parsers = [
        _BuiltFieldParser(
            typed_field=typed_field,
            parse=build_parser_inner(typed_field.field_type, context, type_var_map),
        )
        for typed_field in typed_fields
    ]

    fallbacks = _build_object_parse_fallbacks(
        parsed_type=parsed_type,
        serial_class_data=serial_class_data,
        context=context,
        type_var_map=type_var_map,
    )

    for built_field_parser in built_field_parsers:
        field = built_field_parser.typed_field.field
        field_type = built_field_parser.typed_field.field_type
        serialized_name = resolve_serialized_field_name(
            serial_class_data=serial_class_data,
            field_name=field.name,
            source_encoding=context.options.encoding,
        )
        static_allowed_field_names.add(serialized_name)
        object_field_parsers.append(
            _ObjectFieldParser(
                field_name=field.name,
                serialized_name=serialized_name,
                parse=_identity_parser
                if serial_class_data.has_unconverted_value(field.name)
                else built_field_parser.parse,
                resolve_missing=_build_missing_field_resolver(
                    field=field,
                    field_type=field_type,
                    serial_class_data=serial_class_data,
                ),
                null_default=_build_null_field_default(
                    field=field,
                    field_type=field_type,
                    serial_class_data=serial_class_data,
                ),
                parse_fallback=fallbacks.get(field.name),
            )
        )

    static_allowed_field_names.update(
        fallback.legacy_key for fallback in fallbacks.values()
    )

    return parser_function


def _build_object_parse_fallbacks[ObjectT](
    *,
    parsed_type: type[ObjectT],
    serial_class_data: SerialClassDataInspector[ObjectT],
    context: ParserContext,
    type_var_map: dict[typing.TypeVar, type],
) -> dict[str, ObjectParseFallback]:
    field_names = {field.name for field in get_object_fields(object_type=parsed_type)}
    object_parse_fallbacks: dict[str, ObjectParseFallback] = {}
    for field_name, parse_fallback in serial_class_data.get_parse_fallbacks().items():
        assert field_name in field_names, (
            f"parse fallback for {field_name!r}, which is not a field of {parsed_type}"
        )
        convert = parse_fallback.get_convert()
        object_parse_fallbacks[field_name] = ObjectParseFallback(
            legacy_key=resolve_serialized_field_name(
                serial_class_data=serial_class_data,
                field_name=parse_fallback.legacy_field,
                source_encoding=context.options.encoding,
            ),
            legacy_parser=build_parser_inner(
                parse_fallback_legacy_type(convert),
                context,
                type_var_map,
            ),
            convert=convert,
        )
    return object_parse_fallbacks
