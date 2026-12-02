from __future__ import annotations

import typing
from collections import defaultdict

from pkgs.serialization import SerialType

from .parser_cache import ParserCache, ParserCacheManager
from .parser_function_type import ParserFunction
from .parser_inner import build_parser_inner
from .parser_options import ParserContext, ParserOptions

T = typing.TypeVar("T")

_CACHE_MAP: dict[ParserOptions, ParserCache] = defaultdict(ParserCache)


def build_parser(
    parsed_type: SerialType[T],
    options: ParserOptions,
) -> ParserFunction[T]:
    """
    Consider using CachedParser to provide a cleaner API for storage and API
    data parsing.
    """

    # Keep a cache per ParserOptions type, as they produce distinct parsers
    global_cache = _CACHE_MAP[options]

    context = ParserContext(options=options, cache=ParserCacheManager(global_cache))

    # PEP 695 ``type X[T] = ...`` aliases (and their subscripted forms) are not
    # ``type`` instances, so they can't share the top-level cache keyed on
    # ``type[Any]``. Skip the top-level cache for them; ``build_parser_inner``
    # caches aliases and parameterized object types internally.
    is_alias_type = isinstance(parsed_type, typing.TypeAliasType) or isinstance(
        typing.get_origin(parsed_type), typing.TypeAliasType
    )

    if not is_alias_type:
        cur_parser = global_cache.get(parsed_type)
        if cur_parser is not None:
            return cur_parser

    built_parser = build_parser_inner(parsed_type, context, {})

    if not is_alias_type:
        context.cache.put(parsed_type, built_parser)

    global_cache.update(context.cache.local_cache())

    return built_parser
