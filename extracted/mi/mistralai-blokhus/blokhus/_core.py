import asyncio
import base64
import importlib.metadata
import logging
import sys
import tomllib
from collections import OrderedDict
from collections.abc import Awaitable, Sequence
from contextvars import ContextVar
from pathlib import Path
from typing import TYPE_CHECKING

import pydantic_core

from . import _auth, errors, models
from ._version import __version__
from .terminal import TerminalScriptError

if TYPE_CHECKING:
    from types import ModuleType

    import blokhus_core as core

_LOGGERS = (
    "blokhus",
    "blokhus.sandbox",
    "blokhus.terminal",
    "blokhus._transport",
    "blokhus._tunnel_mux",
    "blokhus._port_forward",
    "blokhus_internal.auth",
)


_ABI = "9a6d34a345343461"
_ENGINE_PIN = "mistralai-blokhus-core=="

context_headers: ContextVar[dict[str, str] | None] = ContextVar(
    "context_headers", default=None
)

_SANDBOX_ERRORS = {
    cls.__name__: cls
    for cls in (
        errors.SandboxSDKError,
        errors.TerminalConnectionError,
        errors.TerminalExitedError,
        errors.DownloadInterruptedError,
        errors.ListenerLostError,
        errors.UploadNotReplayableError,
    )
}
_BUILTIN_ERRORS = {
    "TimeoutError": TimeoutError,
    "ValueError": ValueError,
    "RuntimeError": RuntimeError,
}


def _error(payload: str, output: tuple[str, str] | None) -> BaseException:
    error = pydantic_core.from_json(payload)
    kind, message = error["kind"], error["message"]
    if kind == "ConnectionError":
        return errors.TransportError(message)
    if kind == "TimeoutError" and error["transport"]:
        return errors.TransportTimeoutError(message)
    if kind in _BUILTIN_ERRORS:
        return _BUILTIN_ERRORS[kind](message)
    if kind == "DecodeError":
        return pydantic_core.ValidationError.from_exception_data(
            "blokhus",
            [
                {
                    "type": "json_invalid",
                    "loc": (),
                    "input": message,
                    "ctx": {"error": message},
                }
            ],
        )
    if kind == "OSError" and error["errno"] is None:
        return OSError(message)
    if kind == "OSError" and sys.platform == "win32":
        return OSError(None, error["strerror"], error.get("filename"), error["errno"])
    if kind == "OSError":
        return OSError(error["errno"], error["strerror"], error.get("filename"))
    if kind == "TokenRefusedError":
        return errors.TokenRefusedError(message, error["reason"])
    if output is not None:
        error["detail"]["stdout"], error["detail"]["stderr"] = output
    detail = errors.detail_from_payload(error["detail"], status=0)
    if kind == "SandboxLostError":
        assert isinstance(detail, errors.ApiError), f"Unexpected detail {detail!r}"
        return errors.SandboxLostError(detail, command_id=error["command_id"])
    if kind == "TerminalScriptError":
        assert isinstance(detail, errors.ApiError), f"Unexpected detail {detail!r}"
        return TerminalScriptError(
            detail,
            output=base64.b64decode(error["output"]),
            terminal_code=error["terminal_code"],
        )
    return _SANDBOX_ERRORS[kind](
        detail, command_id=error["command_id"], terminal_code=error["terminal_code"]
    )


_engine: "ModuleType | None" = None


def engine() -> "ModuleType":
    global _engine
    if _engine is not None:
        return _engine
    try:
        import blokhus_core
    except ImportError as error:
        raise ImportError(
            f"blokhus {__version__} needs its native engine, the blokhus_core "
            f"module of ABI {_ABI}, but {sys.executable} {_import_failure(error)}: "
            f"{_engine_fix()}"
        ) from error
    if blokhus_core.__abi__ != _ABI:
        raise ImportError(
            f"blokhus {__version__} needs the blokhus_core of ABI {_ABI}, but "
            f"{sys.executable} loaded ABI {blokhus_core.__abi__} (engine "
            f"{blokhus_core.__version__}) from {blokhus_core.__file__}: "
            f"{_engine_fix()}"
        )
    blokhus_core.set_error_factory(_error)
    blokhus_core.set_logger(_log)
    _engine = blokhus_core
    log_level()
    return _engine


def _import_failure(error: ImportError) -> str:
    if isinstance(error, ModuleNotFoundError) and error.name == "blokhus_core":
        return "found none"
    found = f" from {error.path}" if error.path else ""
    return f"failed to load the one it found{found} ({error})"


def _engine_fix() -> str:
    version = _pinned_engine()
    if version is None:
        return f"install the blokhus_core of ABI {_ABI}"
    image = " (e.g. the cluster's latest GPU image)" if _auth.INTERNAL else ""
    return (
        f"use an image with blokhus_core {version}{image}, or install "
        f"mistralai-blokhus-core=={version}"
    )


def _pinned_engine() -> str | None:
    lock = Path(__file__).parents[2] / "engine.lock"
    if lock.is_file():
        pinned = tomllib.loads(lock.read_text())["version"]
        assert isinstance(pinned, str), f"Unexpected {lock} version {pinned!r}"
        return pinned
    for name in importlib.metadata.packages_distributions().get("blokhus", []):
        sdk = importlib.metadata.distribution(name)
        if sdk.version != __version__:
            continue
        for requirement in sdk.requires or []:
            if requirement.startswith(_ENGINE_PIN):
                return requirement.removeprefix(_ENGINE_PIN)
    return None


def _log(name: str, level: int, message: str) -> None:
    logging.getLogger(name).log(level, message)


def log_level() -> None:
    engine().set_log_level(
        min(logging.getLogger(name).getEffectiveLevel() for name in _LOGGERS)
    )


def settings(config: models.ClientConfig) -> bytes:
    body = config.engine_settings()
    if _auth.INTERNAL:
        _auth.defaults.engine_settings(body)
    return pydantic_core.to_json(body)


_CLIENTS = 16
_clients = OrderedDict[tuple[bytes, object, object], "core.Client"]()


def _running_loop() -> asyncio.AbstractEventLoop | None:
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


def client(config: models.ClientConfig | None) -> "core.Client":
    log_level()
    resolved = config or models.ClientConfig()
    key = settings(resolved)
    provider = resolved.headers_provider
    loop = _running_loop() if provider is not None else None
    cache_key = (key, provider, loop)
    native = _clients.pop(cache_key, None)
    if native is None:
        native = engine().Client(key, provider)
    _clients[cache_key] = native
    if len(_clients) > _CLIENTS:
        _clients.popitem(last=False)
    return native


def values(value: str | Sequence[str] | None) -> list[str]:
    match value:
        case None:
            return []
        case str():
            return [value]
    return list(value)


def headers() -> list[tuple[str, str]] | None:
    extra = context_headers.get()
    return None if not extra else list(extra.items())


async def shielded(cleanup: Awaitable[None]) -> None:
    async def run() -> None:
        await cleanup

    task = asyncio.create_task(run())
    cancelled = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            cancelled = True
    task.result()
    if cancelled:
        raise asyncio.CancelledError
