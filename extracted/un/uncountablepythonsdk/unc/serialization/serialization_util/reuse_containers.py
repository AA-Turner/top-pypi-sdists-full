import dataclasses
import itertools
from collections.abc import Callable, Iterable, Mapping
from typing import Generic, TypeVar

from ..missing_sentry import MISSING_SENTRY

K = TypeVar("K")
InputValue = TypeVar("InputValue")
OutputValue = TypeVar("OutputValue")


@dataclasses.dataclass(frozen=True, kw_only=True)
class ContainerConversion(Generic[K, InputValue, OutputValue]):
    convert_key: Callable[[K], K]
    convert_value: Callable[[InputValue], OutputValue]


def convert_values[InputValue, K, OutputValue](
    values: Iterable[InputValue],
    conversion: ContainerConversion[K, InputValue, OutputValue],
) -> list[OutputValue]:
    return [conversion.convert_value(value) for value in values]


def convert_items[K, InputValue, OutputValue](
    items: Iterable[tuple[K, InputValue]],
    conversion: ContainerConversion[K, InputValue, OutputValue],
) -> dict[K, OutputValue]:
    return {
        conversion.convert_key(key): conversion.convert_value(value)
        for key, value in items
        if value is not MISSING_SENTRY
    }


def convert_list_reusing_input[OutputValue, K](
    values: list[OutputValue],
    conversion: ContainerConversion[K, object, OutputValue],
) -> list[OutputValue]:
    for index, value in enumerate(values):
        converted = conversion.convert_value(value)
        if converted is not value:
            return [
                *itertools.islice(values, index),
                converted,
                *convert_values(itertools.islice(values, index + 1, None), conversion),
            ]
    return values


def _copy_dict_from_first_change[K, OutputValue](
    values: dict[K, OutputValue],
    conversion: ContainerConversion[K, object, OutputValue],
    *,
    index: int,
    converted_key: K,
    converted: OutputValue,
) -> dict[K, OutputValue]:
    copied = dict(itertools.islice(values.items(), index))
    if converted is not MISSING_SENTRY:
        copied[converted_key] = converted
    copied.update(
        convert_items(itertools.islice(values.items(), index + 1, None), conversion)
    )
    return copied


def convert_dict_reusing_input[K, OutputValue](
    values: dict[K, OutputValue],
    conversion: ContainerConversion[K, object, OutputValue],
) -> dict[K, OutputValue]:
    for index, (key, value) in enumerate(values.items()):
        converted_key = conversion.convert_key(key)
        converted = conversion.convert_value(value)
        key_changed = converted_key is not key and (
            converted_key != key or type(converted_key) is not type(key)
        )
        if key_changed or converted is not value or value is MISSING_SENTRY:
            return _copy_dict_from_first_change(
                values,
                conversion,
                index=index,
                converted_key=converted_key,
                converted=converted,
            )
    return values


def convert_dict[K, OutputValue](
    values: Mapping[K, OutputValue],
    conversion: ContainerConversion[K, object, OutputValue],
) -> dict[K, OutputValue]:
    if type(values) is dict:
        return convert_dict_reusing_input(values, conversion)
    return convert_items(values.items(), conversion)


def convert_iterable[OutputValue, K](
    values: Iterable[OutputValue],
    conversion: ContainerConversion[K, object, OutputValue],
) -> list[OutputValue]:
    if type(values) is list:
        return convert_list_reusing_input(values, conversion)
    return convert_values(values, conversion)
