from __future__ import annotations

import functools
import inspect
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from types import TracebackType
from typing import Any, TypeVar

_Fn = TypeVar("_Fn", bound=Callable[..., Any])


@dataclass(frozen=True)
class RealServicesBlock:
    services: frozenset[str]
    outside: RealServicesBlock | None


_block: ContextVar[RealServicesBlock | None] = ContextVar(
    "bitfab_real_services", default=None
)


def calls_real_service(*names: str | None) -> bool:
    block = _block.get()
    return block is not None and any(
        name is not None and name.lower() in block.services for name in names
    )


class RealServices:
    """A ``with`` block or a decorator whose calls reach the named services."""

    services: tuple[str, ...]
    check: Callable[[tuple[str, ...]], None]

    def __enter__(self) -> None:
        self.check(self.services)
        outside = _block.get()
        named = frozenset(service.lower() for service in self.services)
        _block.set(
            RealServicesBlock(
                services=named | (outside.services if outside else frozenset()),
                outside=outside,
            )
        )

    def __exit__(
        self,
        _type: type[BaseException] | None,
        _error: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        block = _block.get()
        _block.set(block.outside if block is not None else None)

    def __call__(self, fn: _Fn) -> _Fn:
        if inspect.isgeneratorfunction(fn) or inspect.isasyncgenfunction(fn):
            raise TypeError(
                "without_sandbox cannot wrap a generator: code that reads it "
                "would run inside the block too. Put the block around the calls "
                "inside it, with no yield in the block."
            )

        if inspect.iscoroutinefunction(fn):

            @functools.wraps(fn)
            async def wrapped_async(*args: Any, **kwargs: Any) -> Any:
                with self:
                    return await fn(*args, **kwargs)

            return wrapped_async  # type: ignore[return-value]

        async def finish(started: Awaitable[Any]) -> Any:
            with self:
                return await started

        @functools.wraps(fn)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            with self:
                result = fn(*args, **kwargs)
            return finish(result) if inspect.iscoroutine(result) else result

        return wrapped  # type: ignore[return-value]
