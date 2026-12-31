"""Wire models shared by the background-process client and server."""

import hashlib
import json
import math
import os
import shlex
from dataclasses import dataclass
from typing import Literal, cast

# Protocol versions: 2 adds `stdio` + pipes stderr tail; 3 adds `envBase` + `owner`;
# 4 adds optional `baseEnv` for `inherit` starts and shell resolution;
# 5 adds `direct` command environment (runs argv with no shell; older servers get `unix`).
PROTOCOL_VERSION = 5
# Newer runtimes speak v2..v5 to surviving sandbox servers when newer fields stay at defaults.
OLDEST_PROTOCOL_VERSION = 2
_VERSION_3_FIELD_DEFAULTS: dict[str, str] = {"envBase": "inherit", "owner": "model"}
MAX_FRAME_BYTES = 1_000_000
DEFAULT_OUTPUT_PAGE_BYTES = 16_000
MAX_OUTPUT_PAGE_BYTES = 64_000
PROCESS_SERVER_HOST = "127.0.0.1"
PROCESS_SERVER_TOKEN_ENV = "MISTRAL_HARNESS_PROCESS_SERVER_TOKEN"
PROCESS_SERVER_STARTUP_PROGRESS_ENV = "MISTRAL_HARNESS_PROCESS_SERVER_STARTUP_PROGRESS_PATH"
# One whole argument of every server command line: another project's process census matches it.
PROCESS_SERVER_MARKER = "--mistral-harness-process-server"
# A frozen host's bootstrap markers. The `bootstrap` ones take a shell and a command, and the
# `exec` ones a program and its JSON argv. A server keeps running from an older build while an
# update replaces the binary it starts its bootstraps from, so the binary keeps every marker an
# older server sends, with that marker's arguments.
POSIX_PTY_BOOTSTRAP_MARKER = "--mistral-harness-posix-pty-bootstrap"
POSIX_PIPES_BOOTSTRAP_MARKER = "--mistral-harness-posix-pipes-bootstrap"
POSIX_PTY_EXEC_MARKER = "--mistral-harness-posix-pty-exec"
POSIX_PIPES_EXEC_MARKER = "--mistral-harness-posix-pipes-exec"
PROCESS_STOP_GRACE_SECONDS = 2.0
PROCESS_FINALIZE_SECONDS = 1.0
# How long past the server's own bound for an operation the client waits for the answer: the
# server answers by its bound minus this, so the answer reaches the client before it gives up.
PROCESS_RESPONSE_MARGIN_SECONDS = 1.0
PROCESS_CLIENT_STARTUP_TIMEOUT_SECONDS = 10.0
PROCESS_CLIENT_CONNECT_TIMEOUT_SECONDS = 3.0
PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS = 10.0
# The last stderr bytes that the server keeps in memory for each pipes process.
STDERR_TAIL_BYTES = 16_384

type JsonValue = None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]
type JsonObject = dict[str, JsonValue]
type BackgroundProcessOperation = Literal[
    "process_start",
    "process_output",
    "process_write",
    "process_list",
    "process_stop",
    "process_wait",
    "process_dispose",
]
# `direct` runs no shell: `command` is `shlex.join(argv)`, and the server runs
# `shlex.split(command)`, its first item looked up on the child's PATH, or from `cwd` when it
# names a directory.
type ProcessCommandEnvironment = Literal["unix", "git_bash", "powershell", "direct"]
# `terminal` gives an interactive PTY; `pipes` avoids canonical line limits/echo (e.g. stdio MCP)
# and keeps only the last `STDERR_TAIL_BYTES` of stderr separately.
type ProcessStdio = Literal["terminal", "pipes"]
# `inherit` uses the server's env; `clean` uses minimal env (POSIX defaults or
# `WINDOWS_CLEAN_ENV_NAMES`) + `CLEAN_ENV_NETWORK_NAMES` plus request `env` verbatim
# (callers validate request `env` upstream).
type ProcessEnvBase = Literal["inherit", "clean"]
CLEAN_ENV_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
CLEAN_ENV_LANG = "C.UTF-8"
# What the `mcp` library's `stdio_client` passes a server on Windows (its
# `DEFAULT_INHERITED_ENV_VARS`), with TMP and COMSPEC.
WINDOWS_CLEAN_ENV_NAMES = (
    "APPDATA",
    "COMSPEC",
    "HOMEDRIVE",
    "HOMEPATH",
    "LOCALAPPDATA",
    "PATH",
    "PATHEXT",
    "PROCESSOR_ARCHITECTURE",
    "SYSTEMDRIVE",
    "SYSTEMROOT",
    "TEMP",
    "TMP",
    "USERNAME",
    "USERPROFILE",
)
_NETWORK_NAMES = (
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
    "REQUESTS_CA_BUNDLE",
    "NODE_EXTRA_CA_CERTS",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "NO_PROXY",
)
# A `clean` child gets these from the server's own environment, in both cases (tools read
# either), never from the request.
CLEAN_ENV_NETWORK_NAMES: tuple[str, ...] = (
    *_NETWORK_NAMES,
    *(name.lower() for name in _NETWORK_NAMES),
)
# Enforced by the Runtime (model tools always pass `model`), not as a sandbox security boundary.
type ProcessOwner = Literal["model", "mcp_host"]
DEFAULT_PROCESS_OWNER: ProcessOwner = "model"

TERMINAL_PROCESS_STATUSES = frozenset({"completed", "failed", "stopped", "orphaned"})


class ProcessProtocolError(Exception):
    """A stable process-server failure that callers can classify."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        details: JsonObject | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}


@dataclass(frozen=True, slots=True)
class Endpoint:
    host: str
    port: int
    token: str
    protocol_version: int
    bundle_digest: str
    start_nonce: str
    server_pid: int
    degraded_state_root: bool
    process_limit: int

    @classmethod
    def from_json(cls, value: object) -> "Endpoint":
        payload = require_object(value, "endpoint")
        host = require_str(payload, "host")
        if host != PROCESS_SERVER_HOST:
            raise ProcessProtocolError(
                "invalid_process_server_endpoint",
                "process-server endpoint must use authenticated loopback TCP",
            )
        return cls(
            host=host,
            port=require_int(payload, "port", minimum=1),
            token=require_str(payload, "token"),
            protocol_version=require_int(payload, "protocolVersion", minimum=1),
            bundle_digest=require_str(payload, "bundleDigest"),
            start_nonce=require_str(payload, "startNonce"),
            server_pid=require_int(payload, "serverPid", minimum=1),
            degraded_state_root=require_bool(payload, "degradedStateRoot"),
            process_limit=require_int(payload, "processLimit", minimum=1),
        )

    def to_json(self) -> JsonObject:
        result: JsonObject = {
            "host": self.host,
            "port": self.port,
            "token": self.token,
            "protocolVersion": self.protocol_version,
            "bundleDigest": self.bundle_digest,
            "startNonce": self.start_nonce,
            "serverPid": self.server_pid,
            "degradedStateRoot": self.degraded_state_root,
        }
        result["processLimit"] = self.process_limit
        return result


@dataclass(frozen=True, slots=True)
class Handshake:
    protocol_version: int
    bundle_digest: str
    start_nonce: str

    @classmethod
    def from_json(cls, value: object) -> "Handshake":
        payload = require_object(value, "handshake response")
        return cls(
            protocol_version=require_int(payload, "protocolVersion", minimum=1),
            bundle_digest=require_str(payload, "bundleDigest"),
            start_nonce=require_str(payload, "startNonce"),
        )


def process_stop_response_timeout_seconds(response_timeout_seconds: float) -> float:
    return max(
        response_timeout_seconds,
        2 * PROCESS_STOP_GRACE_SECONDS + PROCESS_FINALIZE_SECONDS + PROCESS_RESPONSE_MARGIN_SECONDS,
    )


def process_shutdown_response_timeout_seconds(
    process_limit: int,
    response_timeout_seconds: float,
) -> float:
    return (
        process_limit * (2 * PROCESS_STOP_GRACE_SECONDS + PROCESS_FINALIZE_SECONDS)
        + response_timeout_seconds
    )


def process_lifecycle_lock_timeout_seconds(
    process_limit: int,
    connect_timeout_seconds: float,
    response_timeout_seconds: float,
    startup_timeout_seconds: float,
) -> float:
    return (
        2 * connect_timeout_seconds
        + response_timeout_seconds
        + process_shutdown_response_timeout_seconds(process_limit, response_timeout_seconds)
        + startup_timeout_seconds
    )


def process_dispose_timeout_seconds(process_limit: int) -> int:
    return math.ceil(
        2
        * process_lifecycle_lock_timeout_seconds(
            process_limit,
            PROCESS_CLIENT_CONNECT_TIMEOUT_SECONDS,
            PROCESS_CLIENT_RESPONSE_TIMEOUT_SECONDS,
            PROCESS_CLIENT_STARTUP_TIMEOUT_SECONDS,
        )
    )


def encode_frame(value: JsonObject) -> bytes:
    encoded = json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_FRAME_BYTES:
        raise ProcessProtocolError("frame_too_large", "process-server frame is too large")
    return encoded + b"\n"


def decode_frame(value: bytes) -> JsonObject:
    if len(value) > MAX_FRAME_BYTES:
        raise ProcessProtocolError("invalid_request", "process-server frame is too large")
    try:
        decoded = json.loads(value)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProcessProtocolError(
            "invalid_request", "process-server frame must be JSON"
        ) from error
    return require_object(decoded, "process-server frame")


def success(result: JsonValue) -> JsonObject:
    return {"ok": True, "result": result}


def failure(error: ProcessProtocolError) -> JsonObject:
    return {
        "ok": False,
        "error": {
            "code": error.code,
            "message": error.message,
            "details": error.details,
        },
    }


def speaks_protocol_version(version: int) -> bool:
    return OLDEST_PROTOCOL_VERSION <= version <= PROTOCOL_VERSION


def operation_for_server(
    server_version: int,
    operation: BackgroundProcessOperation,
    payload: JsonObject,
) -> tuple[int, JsonObject]:
    """The protocol version and payload that tell ``server_version`` what ``payload`` means.

    An older server gets the request without newer fields that are absent or hold their
    defaults, and a refusal when they don't: it would ignore them. It gets a `direct` start as
    `unix`. A server outside the versions this client speaks gets the request as is, and
    refuses it.
    """
    if server_version == PROTOCOL_VERSION or not speaks_protocol_version(server_version):
        return PROTOCOL_VERSION, payload
    needed: JsonObject = {
        field: payload[field]
        for field, default in _VERSION_3_FIELD_DEFAULTS.items()
        if server_version < 3 and payload.get(field, default) != default
    }
    if server_version < 4 and "baseEnv" in payload:
        needed["baseEnv"] = "<redacted>"
    if server_version < 5 and payload.get("commandEnvironment") == "direct":
        direct_argv(require_str(payload, "command"))
        if os.name == "nt":
            needed["commandEnvironment"] = "direct"
    if needed:
        required = 5 if "commandEnvironment" in needed else (4 if "baseEnv" in needed else 3)
        raise ProcessProtocolError(
            "incompatible_process_server",
            f"{operation} needs process-server protocol {required}, and this "
            f"process server runs protocol {server_version}; it works after the process "
            "server restarts or in a new sandbox",
            details={
                "clientProtocolVersion": PROTOCOL_VERSION,
                "serverProtocolVersion": server_version,
                "fields": needed,
            },
        )
    # TODO: remove the v2-v4 `direct` -> `unix` rolling-upgrade fallback once protocol v5 is
    # deployed across all sandboxes.
    if server_version < 5 and payload.get("commandEnvironment") == "direct":
        payload = {**payload, "commandEnvironment": "unix"}
    if server_version >= 3:
        return server_version, payload
    return server_version, {
        key: value for key, value in payload.items() if key not in _VERSION_3_FIELD_DEFAULTS
    }


def require_version_payload(protocol_version: int, payload: JsonObject) -> None:
    """Refuse a frame carrying fields introduced in a newer protocol version."""
    if protocol_version >= PROTOCOL_VERSION:
        return
    forbidden = (
        *(("baseEnv",) if protocol_version < 4 else ()),
        *(_VERSION_3_FIELD_DEFAULTS if protocol_version < 3 else ()),
    )
    present = sorted(field for field in forbidden if field in payload)
    if protocol_version < 5 and payload.get("commandEnvironment") == "direct":
        present.append("commandEnvironment direct")
    if present:
        raise ProcessProtocolError(
            "invalid_request",
            f"protocol {protocol_version} requests cannot carry {', '.join(present)}",
        )


def process_id_for(session_id: str, action_id: str, call_id: str) -> str:
    identity = _stable_identity("process", session_id, action_id, call_id)
    return f"process-{_session_tag(session_id)}-{identity}"


def operation_id_for(kind: str, session_id: str, action_id: str, call_id: str) -> str:
    identity = _stable_identity(kind, session_id, action_id, call_id)
    return f"operation-{_session_tag(session_id)}-{identity}"


def process_id_belongs_to(session_id: str, process_id: str) -> bool:
    return process_id.startswith(f"process-{_session_tag(session_id)}-")


def require_object(value: object, name: str) -> JsonObject:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ProcessProtocolError("invalid_request", f"{name} must be an object")
    return value


def require_str(value: JsonObject, key: str, *, allow_empty: bool = False) -> str:
    item = value.get(key)
    if not isinstance(item, str) or (not allow_empty and not item):
        raise ProcessProtocolError("invalid_request", f"{key} must be a non-empty string")
    return item


def optional_str(value: JsonObject, key: str, *, default: str = "") -> str:
    item = value.get(key, default)
    if not isinstance(item, str):
        raise ProcessProtocolError("invalid_request", f"{key} must be a string")
    return item


def require_int(value: JsonObject, key: str, *, minimum: int | None = None) -> int:
    item = value.get(key)
    if (
        not isinstance(item, int)
        or isinstance(item, bool)
        or (minimum is not None and item < minimum)
    ):
        qualifier = f" greater than or equal to {minimum}" if minimum is not None else ""
        raise ProcessProtocolError("invalid_request", f"{key} must be an integer{qualifier}")
    return item


def optional_int(
    value: JsonObject,
    key: str,
    *,
    default: int,
    minimum: int = 0,
    maximum: int | None = None,
) -> int:
    if key not in value:
        return default
    item = require_int(value, key, minimum=minimum)
    if maximum is not None and item > maximum:
        raise ProcessProtocolError(
            "invalid_request",
            f"{key} must be less than or equal to {maximum}",
        )
    return item


def require_bool(value: JsonObject, key: str) -> bool:
    item = value.get(key)
    if not isinstance(item, bool):
        raise ProcessProtocolError("invalid_request", f"{key} must be a boolean")
    return item


def require_command_environment(value: JsonObject, key: str) -> ProcessCommandEnvironment:
    item = require_str(value, key)
    if item not in {"unix", "git_bash", "powershell", "direct"}:
        raise ProcessProtocolError(
            "invalid_request",
            f"{key} must be unix, git_bash, powershell, or direct",
        )
    return cast(ProcessCommandEnvironment, item)


def direct_argv(command: str) -> list[str]:
    try:
        argv = shlex.split(command)
    except ValueError as error:
        raise ProcessProtocolError(
            "invalid_request", f"a direct command must be shlex.join(argv): {error}"
        ) from error
    if not argv or not argv[0]:
        raise ProcessProtocolError("invalid_request", "a direct command must name a program")
    return argv


def optional_process_stdio(value: JsonObject, key: str) -> ProcessStdio:
    item = optional_str(value, key, default="terminal")
    if item not in {"terminal", "pipes"}:
        raise ProcessProtocolError("invalid_request", f"{key} must be terminal or pipes")
    return cast(ProcessStdio, item)


def optional_env_base(value: JsonObject, key: str) -> ProcessEnvBase:
    item = optional_str(value, key, default="inherit")
    if item not in {"inherit", "clean"}:
        raise ProcessProtocolError("invalid_request", f"{key} must be inherit or clean")
    return cast(ProcessEnvBase, item)


def optional_process_owner(value: JsonObject, key: str) -> ProcessOwner:
    item = optional_str(value, key, default=DEFAULT_PROCESS_OWNER)
    if item not in {"model", "mcp_host"}:
        raise ProcessProtocolError("invalid_request", f"{key} must be model or mcp_host")
    return cast(ProcessOwner, item)


def _stable_identity(*parts: str) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part.encode("utf-8"))
        digest.update(b"\0")
    return digest.hexdigest()[:24]


def _session_tag(session_id: str) -> str:
    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:12]
