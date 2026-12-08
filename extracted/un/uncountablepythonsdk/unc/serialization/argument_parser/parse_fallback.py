import dataclasses
import inspect
import typing
from collections.abc import Callable, Mapping

from .parser_function_type import ParserFunction


@dataclasses.dataclass(kw_only=True, frozen=True)
class ObjectParseFallback:
    legacy_key: str
    legacy_parser: ParserFunction[object]
    convert: Callable[[typing.Any], object]

    def applies(self, *, value: Mapping[str, object], field_raw_value: object) -> bool:
        return (
            field_raw_value is dataclasses.MISSING or field_raw_value is None
        ) and value.get(self.legacy_key) is not None

    def parse(self, value: Mapping[str, object]) -> object:
        return self.convert(self.legacy_parser(value[self.legacy_key]))


def parse_fallback_legacy_type(convert: Callable[..., object]) -> typing.Any:
    legacy_parameter = next(iter(inspect.signature(convert).parameters))
    return typing.get_type_hints(convert, include_extras=True)[legacy_parameter]
