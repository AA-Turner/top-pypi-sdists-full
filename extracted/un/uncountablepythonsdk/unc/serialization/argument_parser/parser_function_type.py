from __future__ import annotations

import typing

T = typing.TypeVar("T")
ParserFunction = typing.Callable[[typing.Any], T]
