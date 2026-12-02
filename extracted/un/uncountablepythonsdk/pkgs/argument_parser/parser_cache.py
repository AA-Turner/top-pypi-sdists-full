from __future__ import annotations

import types
import typing
from collections.abc import Hashable

from .parser_function_type import ParserFunction

T = typing.TypeVar("T")
AliasParserCacheKey = tuple[typing.TypeAliasType, tuple[Hashable, ...]]
ParserCacheKey = (
    type[typing.Any] | typing.TypeAliasType | types.UnionType | AliasParserCacheKey
)
ParserCache = dict[
    ParserCacheKey,
    ParserFunction[typing.Any],
]


class ParserCacheManager:
    def __init__(self, global_cache: ParserCache) -> None:
        self._global_cache = global_cache
        self._local_cache: ParserCache = dict()

    def get(self, key: ParserCacheKey) -> ParserFunction[typing.Any] | None:
        if key in self._local_cache:
            return self._local_cache[key]
        return self._global_cache.get(key)

    def put(self, key: ParserCacheKey, value: ParserFunction[typing.Any]) -> None:
        self._local_cache[key] = value

    def local_cache(self) -> ParserCache:
        return self._local_cache
