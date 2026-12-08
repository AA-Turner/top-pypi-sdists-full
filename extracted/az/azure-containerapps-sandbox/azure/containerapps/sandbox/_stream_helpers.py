"""Shared wire protocol for ACA Sandboxes exec, process, and log streams."""

from __future__ import annotations

import base64
import binascii
import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlencode

from azure.core.exceptions import AzureError
from azure.core.rest import HttpRequest

from azure.containerapps.sandbox._url_helpers import _sandbox_url
from azure.containerapps.sandbox._websocket_helpers import _validate_timeout


class SandboxStreamError(AzureError):
    """A sandbox WebSocket upgrade, handshake, or stream protocol failed."""


@dataclass(frozen=True)
class SandboxExecEvent:
    """One exec event. Output is raw bytes, not decoded text.

    ``type`` is ``stdout``, ``stderr``, ``exit_code``, ``error``, or ``closed``.
    Only the corresponding payload fields are populated.
    """

    type: Literal["stdout", "stderr", "exit_code", "error", "closed"]
    data: bytes | None = None
    exit_code: int | None = None
    message: str | None = None
    code: int | None = None
    reason: str | None = None


def _stream_url(
    client: Any,
    operation: str,
    container_name: str | None,
    connect_timeout: float,
    close_timeout: float,
) -> str:
    _validate_timeout(connect_timeout, "connect_timeout")
    _validate_timeout(close_timeout, "close_timeout")
    return _sandbox_url(
        client._endpoint, client._subscription_id, client._resource_group,
        client._sandbox_group, client._sandbox_id, client._api_version,
        operation, container_name,
    ).replace("https://", "wss://", 1)


def _validate_dimensions(height: int, width: int) -> None:
    for value in (height, width):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("Exec terminal dimensions must be unsigned 32-bit integers.")


def _exec_start_message(
    command: str,
    *,
    arguments: Sequence[str] | None,
    environment: Mapping[str, str] | None,
    working_directory: str | None,
    user: str | None,
    allocate_terminal: bool,
    enable_standard_input: bool,
    height: int,
    width: int,
    run_detached: bool,
) -> str:
    if not isinstance(command, str) or not command:
        raise ValueError("Exec session command must be a nonempty string.")
    if arguments is not None and (
        isinstance(arguments, (str, bytes))
        or not isinstance(arguments, Sequence)
        or any(not isinstance(arg, str) for arg in arguments)
    ):
        raise TypeError("arguments must be a sequence of strings.")
    if environment is not None and (
        not isinstance(environment, Mapping)
        or any(not isinstance(k, str) or not isinstance(v, str) for k, v in environment.items())
    ):
        raise TypeError("environment must map strings to strings.")
    for name, value in (("working_directory", working_directory), ("user", user)):
        if value is not None and not isinstance(value, str):
            raise TypeError(f"{name} must be a string or None.")
    for name, value in (
        ("allocate_terminal", allocate_terminal),
        ("enable_standard_input", enable_standard_input),
        ("run_detached", run_detached),
    ):
        if not isinstance(value, bool):
            raise TypeError(f"{name} must be a bool.")
    _validate_dimensions(height, width)
    start = {
        "command": command, "args": list(arguments or ()), "environment": dict(environment or {}),
        "tty": allocate_terminal, "stdin": enable_standard_input,
        "height": height, "width": width, "detach": run_detached,
    }
    if working_directory is not None:
        start["workingDirectory"] = working_directory
    if user is not None:
        start["user"] = user
    message = json.dumps({"type": "start", "start": start}, separators=(",", ":"))
    if len(message.encode("utf-8")) > 1024 * 1024:
        raise ValueError("Exec start message exceeds the service's maximum size (1 MiB).")
    return message


def _exec_frame(message: str) -> SandboxExecEvent | str:
    try:
        frame = json.loads(message)
    except (ValueError, RecursionError) as exc:
        raise SandboxStreamError("Malformed exec stream JSON.") from exc
    if not isinstance(frame, dict):
        raise SandboxStreamError("Exec stream message must be a JSON object.")
    kind = frame.get("type")
    data = frame.get("data")
    if kind == "session_id":
        if not isinstance(data, str) or not data.strip():
            raise SandboxStreamError("Exec acknowledgement has no valid session ID.")
        return data
    if kind in ("stdout", "stderr"):
        if not isinstance(data, str):
            raise SandboxStreamError("Exec output has no valid data.")
        try:
            decoded = base64.b64decode(data, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise SandboxStreamError("Exec output is not valid base64.") from exc
        if base64.b64encode(decoded).decode("ascii") != data:
            raise SandboxStreamError("Exec output is not valid base64.")
        return SandboxExecEvent(kind, data=decoded)
    if kind == "exit_code":
        code = frame.get("exitCode")
        if isinstance(code, bool) or not isinstance(code, int) or not -(2**31) <= code < 2**31:
            raise SandboxStreamError("Exec exit event has no valid exitCode.")
        return SandboxExecEvent("exit_code", exit_code=code)
    if kind == "error":
        if not isinstance(data, str):
            raise SandboxStreamError("Exec error event has no valid data.")
        return SandboxExecEvent("error", message=data)
    raise SandboxStreamError("Unknown exec event type.")


def _session_id(message: str | None) -> str:
    if message is None:
        raise SandboxStreamError("Exec connection closed before the session started.")
    event = _exec_frame(message)
    if isinstance(event, str):
        return event
    if event.type == "error":
        raise SandboxStreamError(f"Exec session failed to start: {event.message}")
    raise SandboxStreamError("Expected an exec session ID acknowledgement.")


def _input_messages(data: bytes | bytearray | memoryview) -> Iterator[str]:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("Exec input requires bytes, bytearray, or memoryview.")
    payload = bytes(data)
    return (
        json.dumps({"type": "stdin", "data": base64.b64encode(payload[i:i + 8192]).decode("ascii")})
        for i in range(0, len(payload), 8192)
    )


def _resize_message(height: int, width: int) -> str:
    _validate_dimensions(height, width)
    return json.dumps({"type": "resize", "resize": {"height": height, "width": width}})


def _log_request(
    client: Any,
    tail_lines: int,
    log_format: Literal["text", "json"],
    follow: bool,
    container_name: str | None,
) -> HttpRequest:
    if isinstance(tail_lines, bool) or not isinstance(tail_lines, int) or not 0 <= tail_lines <= 300:
        raise ValueError("tail_lines must be an integer between 0 and 300.")
    if log_format not in ("text", "json"):
        raise ValueError('log_format must be "text" or "json".')
    if not isinstance(follow, bool):
        raise TypeError("follow must be a bool.")
    url = _sandbox_url(
        client._endpoint, client._subscription_id, client._resource_group,
        client._sandbox_group, client._sandbox_id, client._api_version,
        "logstream", container_name,
    )
    url += "&" + urlencode({"tailLines": tail_lines, "logFormat": log_format, "follow": str(follow).lower()})
    return HttpRequest("GET", url, headers={
        "Accept": "application/x-ndjson" if log_format == "json" else "text/plain",
    })
