from __future__ import annotations

import dataclasses
import reprlib
import typing
from collections.abc import Mapping, Sequence
from typing import override

import msgspec

_VALUE_REPR_MAX_LENGTH = 120
_MAX_UNION_MEMBERS_WITH_FIELD_NAMES = 4


def _format_value(value: object) -> str:
    value_repr = reprlib.Repr(
        maxstring=_VALUE_REPR_MAX_LENGTH, maxother=_VALUE_REPR_MAX_LENGTH
    ).repr(value)
    if len(value_repr) <= _VALUE_REPR_MAX_LENGTH:
        return value_repr
    return f"{value_repr[: _VALUE_REPR_MAX_LENGTH - 3]}..."


class ExpectedUnion(msgspec.Struct, kw_only=True, frozen=True):
    discriminator: str
    member_field_names: Mapping[str, Sequence[str]]


def _describe_union_members(*, expected_union: ExpectedUnion) -> str:
    member_field_names = expected_union.member_field_names
    if len(member_field_names) > _MAX_UNION_MEMBERS_WITH_FIELD_NAMES:
        return ", ".join(member_field_names)
    return ", ".join(
        f"{discriminant} {{{', '.join(field_names)}}}"
        for discriminant, field_names in member_field_names.items()
    )


def _format_message(message: str, value: object) -> str:
    if value is dataclasses.MISSING:
        return message
    return f"{message} (value: {_format_value(value)})"


def _formatted_cause(*, error: ParserError) -> BaseException | None:
    cause = error.__cause__
    if isinstance(cause, BaseExceptionGroup) and len(cause.exceptions) == 1:
        return cause.exceptions[0]
    return cause


def _format_exception_chain(*, exception: BaseException) -> str:
    messages: list[str] = []
    current: BaseException | None = exception
    while current is not None:
        if isinstance(current, ParserError):
            messages.append(_format_message(current.error_message, current.value))
            current = _formatted_cause(error=current)
        elif isinstance(current, BaseExceptionGroup):
            member_chains = " | ".join(
                f"[{_format_exception_chain(exception=member)}]"
                for member in current.exceptions
            )
            messages.append(f"{current.message}: {member_chains}")
            break
        else:
            messages.append(str(current))
            break
    return " → ".join(messages)


class ParserError(ValueError):
    """Raised when argument parsing fails. Carries structured context about the failure."""

    def __init__(
        self,
        message: str,
        *,
        value: typing.Any = dataclasses.MISSING,
        expected_type: typing.Any = None,
        field_name: str | None = None,
    ) -> None:
        self.error_message = message
        self.value = value
        self.expected_type = expected_type
        self.field_name = field_name
        super().__init__(message)

    @override
    def __str__(self) -> str:
        return _format_message(self.error_message, self.value)

    def error_chain(self) -> list[ParserError]:
        errors: list[ParserError] = []
        current: BaseException | None = self
        while isinstance(current, ParserError):
            errors.append(current)
            current = current.__cause__
        return errors

    def format_error_chain(self) -> str:
        return _format_exception_chain(exception=self)


class ParserExtraFieldsError(ParserError):
    extra_fields: set[str]

    def __init__(self, extra_fields: set[str], *, allowed_fields: set[str]) -> None:
        self.extra_fields = extra_fields
        super().__init__(
            f"extra fields were provided: {', '.join(sorted(extra_fields))};"
            f" allowed fields: {', '.join(sorted(allowed_fields))}",
        )


class ParserUnionExpectedObjectError(ParserError):
    expected_union: ExpectedUnion

    def __init__(self, *, value: object, expected_union: ExpectedUnion) -> None:
        self.expected_union = expected_union
        super().__init__(
            f"expected-object-for-union; found {type(value).__name__} where an object"
            f" with {expected_union.discriminator} set to one of:"
            f" {_describe_union_members(expected_union=expected_union)} was expected",
            value=value,
        )


class ParserUnionMissingDiscriminantError(ParserError):
    expected_union: ExpectedUnion

    def __init__(self, *, expected_union: ExpectedUnion) -> None:
        self.expected_union = expected_union
        super().__init__(
            f"missing-union-discriminant; set {expected_union.discriminator} to one"
            f" of: {_describe_union_members(expected_union=expected_union)}"
        )


class ParserUnionUnknownDiscriminantError(ParserError):
    expected_union: ExpectedUnion

    def __init__(self, *, discriminant: str, expected_union: ExpectedUnion) -> None:
        self.expected_union = expected_union
        super().__init__(
            f"missing-type-for-union-discriminant; {expected_union.discriminator}"
            f" must be one of: {_describe_union_members(expected_union=expected_union)}",
            value=discriminant,
        )


class ParserEnumError(ParserError):
    valid_values: set[str]

    def __init__(
        self,
        *,
        value: object,
        enum_type: type,
        valid_values: set[str],
    ) -> None:
        self.valid_values = valid_values
        message = (
            f"'{value}' is not a valid string enum of type {enum_type.__name__}."
            f" Valid values: {', '.join(sorted(valid_values))}."
        )
        super().__init__(message, value=value, expected_type=enum_type)


class ParserExpectedObjectError(ParserError):
    actual_type: type

    def __init__(self, *, value: object, expected_type: type) -> None:
        self.actual_type = type(value)
        super().__init__(
            f"expected-object; found {self.actual_type.__name__} where an object of "
            f"type {expected_type.__name__} was expected",
            value=value,
            expected_type=expected_type,
        )


class ParserPayloadTooLargeError(ParserError):
    max_bytes: int

    def __init__(self, *, max_bytes: int) -> None:
        self.max_bytes = max_bytes
        super().__init__(
            f"payload-too-large; the encoded payload exceeds {max_bytes} bytes"
        )


class ParserTypeError(ParserError): ...
