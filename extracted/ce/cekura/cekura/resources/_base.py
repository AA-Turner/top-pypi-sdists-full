"""Base classes and async generation for resource classes."""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from cekura._http import AsyncHTTPClient, SyncHTTPClient


class _Unset:
    """Sentinel for "the caller did not pass this".

    ``None`` cannot double as "unset" in a request body: some endpoints treat an
    absent key and an explicit ``null`` differently (an absent ``expected_value``
    records a pass, ``null`` records N/A). Query params need none of this —
    ``_resolve_path`` already drops ``None`` values.
    """


UNSET = _Unset()


def body(**fields: Any) -> dict:
    """Build a request body, dropping only the fields the caller left UNSET.

    Use where an explicit ``None`` must survive as a JSON ``null``.
    """
    return {k: v for k, v in fields.items() if not isinstance(v, _Unset)}


def omit_none(**fields: Any) -> dict:
    """Build a request body, dropping fields that are ``None``.

    Use where ``null`` carries no meaning, so an omitted argument and ``None``
    should both mean "let the backend default apply". Callers that pass optional
    values straight through (the CLI, whose flags default to ``None``) want this
    one — :func:`body` would forward those as nulls.
    """
    return {k: v for k, v in fields.items() if v is not None}


class SyncResource:
    def __init__(self, http: "SyncHTTPClient") -> None:
        self._http = http


class AsyncResource:
    def __init__(self, http: "AsyncHTTPClient") -> None:
        self._http = http


def make_async(sync_cls: type, overrides: dict | None = None) -> type:
    """Generate an Async resource class from a Sync resource class.

    All public methods are converted to async by awaiting the _http.request call.
    Methods in `overrides` dict replace the auto-generated ones (for custom logic like polling).
    """
    overrides = overrides or {}
    namespace: dict[str, Any] = {}

    for name in dir(sync_cls):
        if name.startswith("_"):
            continue
        method = getattr(sync_cls, name)
        if not callable(method):
            continue

        if name in overrides:
            namespace[name] = overrides[name]
            continue

        namespace[name] = _async_from_sync(method)

    cls = type(f"Async{sync_cls.__name__}", (AsyncResource,), namespace)
    cls.__module__ = sync_cls.__module__
    cls.__doc__ = sync_cls.__doc__
    return cls


def _async_from_sync(sync_fn):
    """Create an async version of a sync resource method.

    Works because every sync method's body is:
        return self._http.request(method, path, ...)
    In async, self._http.request is a coroutine, so we just await it.
    The trick: we exec the same method body but the async _http client
    returns a coroutine from .request(), so we await the result.
    """
    sig = inspect.signature(sync_fn)
    params = list(sig.parameters.keys())[1:]  # skip 'self'

    # Build matching async function signature
    if not params:
        async def wrapper(self):
            return await sync_fn(self)
        wrapper.__name__ = sync_fn.__name__
        wrapper.__doc__ = sync_fn.__doc__
        return wrapper

    # For methods with parameters, use **kwargs to forward everything
    async def wrapper(self, *args, **kwargs):
        return await sync_fn(self, *args, **kwargs)

    wrapper.__name__ = sync_fn.__name__
    wrapper.__doc__ = sync_fn.__doc__
    return wrapper
