from __future__ import annotations

import dataclasses
import reprlib
import typing
from typing import override

_VALUE_REPR_MAX_LENGTH = 120


def _format_value(value: object) -> str:
    value_repr = reprlib.Repr(
        maxstring=_VALUE_REPR_MAX_LENGTH, maxother=_VALUE_REPR_MAX_LENGTH
    ).repr(value)
    if len(value_repr) <= _VALUE_REPR_MAX_LENGTH:
        return value_repr
    return f"{value_repr[: _VALUE_REPR_MAX_LENGTH - 3]}..."


def _format_message(message: str, value: object) -> str:
    if value is dataclasses.MISSING:
        return message
    return f"{message} (value: {_format_value(value)})"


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
        messages: list[str] = []
        current: BaseException | None = self
        while current is not None:
            if isinstance(current, ParserError):
                messages.append(_format_message(current.error_message, current.value))
                current = current.__cause__
            else:
                messages.append(str(current))
                break

        if len(messages) <= 1:
            return _format_message(self.error_message, self.value)

        return " → ".join(messages)


class ParserExtraFieldsError(ParserError):
    extra_fields: set[str]

    def __init__(self, extra_fields: set[str]) -> None:
        self.extra_fields = extra_fields
        super().__init__(
            f"extra fields were provided: {', '.join(extra_fields)}",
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
        message = f"'{value}' is not a valid string enum of type {enum_type.__name__}."
        super().__init__(message, value=value, expected_type=enum_type)


class ParserTypeError(ParserError): ...
