"""Standard-library result contract for sandbox tool execution."""

from typing import Literal, Required, TypedDict

type JsonValue = None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]


class SandboxToolFailure(TypedDict):
    code: str
    message: str
    retryable: bool
    details: JsonValue


class SandboxToolSucceeded(TypedDict, total=False):
    outcome: Required[Literal["succeeded"]]
    output: JsonValue
    content: list[JsonValue]
    annotations: dict[str, JsonValue]
    duration_ms: int
    """How long the operation ran in the sandbox, in milliseconds."""


class SandboxToolFailed(TypedDict, total=False):
    outcome: Required[Literal["failed"]]
    failure: Required[SandboxToolFailure]
    output: JsonValue
    annotations: dict[str, JsonValue]
    duration_ms: int
    """How long the operation ran in the sandbox, in milliseconds."""


type SandboxToolResponse = SandboxToolSucceeded | SandboxToolFailed


class SandboxToolError(Exception):
    """An expected model-visible failure produced by a sandbox tool."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        details: JsonValue = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


def build_sandbox_tool_failure(
    code: str,
    message: str,
    *,
    details: JsonValue = None,
) -> SandboxToolFailure:
    return {
        "code": code,
        "message": message,
        "retryable": False,
        "details": details,
    }


def build_permission_denied(path: object) -> SandboxToolError:
    """Build the shared expected failure for inaccessible workspace content."""

    normalized_path = str(path)
    return SandboxToolError(
        "permission_denied",
        f"Permission denied: {normalized_path}",
        details={"path": normalized_path},
    )


def build_sandbox_tool_response(
    *,
    output: JsonValue = None,
    content: list[JsonValue] | None = None,
    annotations: dict[str, JsonValue] | None = None,
    failure: SandboxToolFailure | None = None,
) -> SandboxToolResponse:
    if failure is None:
        response = SandboxToolSucceeded(outcome="succeeded")
        if content:
            response["content"] = content
    else:
        response = SandboxToolFailed(outcome="failed", failure=failure)
    if output is not None:
        response["output"] = output
    if annotations:
        response["annotations"] = annotations
    return response


def build_bash_tool_response(
    *,
    command: str,
    stdout: str,
    stderr: str,
    returncode: int,
    was_truncated: bool,
    timed_out: bool,
    timeout_seconds: int,
) -> SandboxToolResponse:
    """Classify one completed bash process without depending on its host."""

    output: dict[str, JsonValue] = {
        "command": command,
        "stdout": stdout,
        "stderr": stderr,
        "returncode": returncode,
        "was_truncated": was_truncated,
    }
    if timed_out:
        failure = build_sandbox_tool_failure(
            "tool_timeout",
            f"Command timed out after {timeout_seconds}s: {command!r}",
            details={"command": command, "timeout_seconds": timeout_seconds},
        )
        return build_sandbox_tool_response(output=output, failure=failure)
    if returncode != 0:
        failure = build_sandbox_tool_failure(
            "command_failed",
            f"Command failed. Return code: {returncode}",
            details={"command": command, "returncode": returncode},
        )
        return build_sandbox_tool_response(output=output, failure=failure)
    return build_sandbox_tool_response(output=output)


__all__ = [
    "JsonValue",
    "SandboxToolError",
    "SandboxToolFailed",
    "SandboxToolFailure",
    "SandboxToolResponse",
    "SandboxToolSucceeded",
    "build_bash_tool_response",
    "build_permission_denied",
    "build_sandbox_tool_failure",
    "build_sandbox_tool_response",
]
