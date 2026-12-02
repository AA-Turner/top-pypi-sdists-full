from __future__ import annotations

import dataclasses
import typing
from enum import Enum, auto

from .parser_cache import ParserCacheManager

T = typing.TypeVar("T")


class SourceEncoding(Enum):
    API = auto()
    STORAGE = auto()


@dataclasses.dataclass(frozen=True, eq=True)
class ParserOptions:
    encoding: SourceEncoding
    strict_property_parsing: bool = False

    @staticmethod
    def Api(*, strict_property_parsing: bool = False) -> ParserOptions:
        return ParserOptions(
            encoding=SourceEncoding.API, strict_property_parsing=strict_property_parsing
        )

    @staticmethod
    def Storage(*, strict_property_parsing: bool = False) -> ParserOptions:
        return ParserOptions(
            encoding=SourceEncoding.STORAGE,
            strict_property_parsing=strict_property_parsing,
        )

    @property
    def is_api_encoding(self) -> bool:
        return self.encoding == SourceEncoding.API

    @property
    def allow_direct_type(self) -> bool:
        """This allows parsing from a DB column without having to check whether it's
        the native format of the type, a JSON column, or a string encoding."""
        return self.encoding == SourceEncoding.STORAGE


@dataclasses.dataclass(frozen=True)
class ParserContext:
    options: ParserOptions
    cache: ParserCacheManager
