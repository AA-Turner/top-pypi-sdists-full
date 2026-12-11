from __future__ import annotations

import sys
import typing
from typing import override

from ..annotation import SerialType
from ..usage import Usage
from .parser_base import ParserBase
from .parser_builder import build_parser
from .parser_error import ParserError
from .parser_function_type import ParserFunction
from .parser_options import ParserOptions

T = typing.TypeVar("T")


def _resolve_usage_from_module(args: object) -> Usage | None:
    module_name = getattr(args, "__module__", None)
    if module_name is None:
        return None
    marker = getattr(sys.modules.get(module_name), "__spec_usage__", None)
    if marker is None:
        return None
    return Usage(marker)


def _resolve_usage(args: SerialType[typing.Any]) -> Usage:
    seen: set[int] = set()

    def _inner(cur: object) -> Usage | None:
        cur_id = id(cur)
        if cur_id in seen:
            return None
        seen.add(cur_id)

        best = _resolve_usage_from_module(cur)
        for nested in typing.get_args(cur):
            nested_usage = _inner(nested)
            if nested_usage is None:
                continue
            # For alias/union roots, enforce against the most permissive nested
            # usage so a non-live branch cannot bypass the gate.
            if best is None or nested_usage.permits(best):
                best = nested_usage
        return best

    resolved = _inner(args)
    return Usage.live if resolved is None else resolved


class CachedParserBase(ParserBase[T], typing.Generic[T]):
    def __init__(
        self,
        args: SerialType[T],
        allowed_usage: Usage,
        strict_property_parsing: bool = False,
    ):
        self.arguments = args
        self.allowed_usage = allowed_usage
        self.parser_api: ParserFunction[T] | None = None
        self.parser_storage: ParserFunction[T] | None = None
        self.strict_property_parsing = strict_property_parsing
        self._usage_checked = False

    def ensure_usage_allowed(self) -> None:
        if self._usage_checked:
            return
        actual = _resolve_usage(self.arguments)
        if not self.allowed_usage.permits(actual):
            raise ParserError(
                f"cannot parse '{actual.value}' type {self.arguments!r} on a "
                f"'{self.allowed_usage.value}' surface"
            )
        self._usage_checked = True

    @override
    def parse_api(self, args: typing.Any) -> T:
        """
        Parses data coming from an API/Endpoint

        Reads each snake_case field from its camelCase key, for example
        `status_category` from `statusCategory`. A field in the serial_class
        `unconverted_keys` reads its own name, and a field in
        `emit_api_overrides` reads its override. The parser reads the Python
        field name of a msgspec struct and ignores `msgspec.field(name=...)`.

        A missing key reads the field default. When the field has no default,
        a missing key reads MISSING_SENTRY for a `MissingType[T]` field, None
        for an optional field (`T | None`), False for a bool field, and raises
        ParserError for any other field. A field in the serial_class
        `parse_require` raises ParserError for a missing key, also when it has
        a default. A null value of a non-optional field with a default reads
        the default. When the field is in `parse_require`, a null value
        raises ParserError instead.

        NOTE: Some places use this to parse storage data due to backwards
        compatibility. If your data is coming from the DB or a file, it is
        preferred to use parse_storage.
        """
        self.ensure_usage_allowed()
        if self.parser_api is None:
            self.parser_api = build_parser(
                self.arguments,
                ParserOptions.Api(
                    strict_property_parsing=self.strict_property_parsing,
                ),
            )
        return self.parser_api(args)

    @override
    def parse_storage(self, args: typing.Any) -> T:
        """
        Parses data coming from the database or file.

        Reads each field from a key equal to its Python field name, with no
        camelCase conversion. Resolves a missing key or a null value as
        `parse_api` does.
        """
        self.ensure_usage_allowed()
        if self.parser_storage is None:
            self.parser_storage = build_parser(
                self.arguments,
                ParserOptions.Storage(
                    strict_property_parsing=self.strict_property_parsing,
                ),
            )
        return self.parser_storage(args)


class CachedParser(CachedParserBase[T], typing.Generic[T]):
    def __init__(self, args: SerialType[T], strict_property_parsing: bool = False):
        super().__init__(args, Usage.live, strict_property_parsing)


class InternalCachedParser(CachedParserBase[T], typing.Generic[T]):
    def __init__(self, args: SerialType[T], strict_property_parsing: bool = False):
        super().__init__(args, Usage.internal, strict_property_parsing)


class TestCachedParser(CachedParserBase[T], typing.Generic[T]):
    def __init__(self, args: SerialType[T], strict_property_parsing: bool = False):
        super().__init__(args, Usage.testing, strict_property_parsing)
