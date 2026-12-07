"""Provisioning failure contract: the error type, its stages, and authored-code detection.

Kept free of tool routing so lifecycle models import it without pulling in ``sandbox.py``.
"""

from typing import Literal

from .activity_errors import (
    application_error_type,
    is_activity_error,
)

type SandboxProvisioningProgressStage = Literal[
    "create", "proxy", "setup", "hooks", "workspace", "skills"
]
type SandboxProvisioningStage = Literal[
    "create", "proxy", "setup", "hooks", "workspace", "skills", "timeout"
]


class SandboxProvisioningError(Exception):
    """The provisioning sequence could not produce a ready sandbox."""

    def __init__(
        self,
        message: str,
        *,
        stage: SandboxProvisioningStage,
        retryable: bool,
        replacing: bool,
        fresh_sandbox_attempts: int = 1,
        authored: bool = False,
    ) -> None:
        super().__init__(message)
        self.stage: SandboxProvisioningStage = stage
        self.retryable = retryable
        # Whether the provisioning was replacing an earlier sandbox of the Session: a lost one,
        # or one released while the Session was idle.
        self.replacing = replacing
        # How many sandboxes the failed step allows in total.
        self.fresh_sandbox_attempts = fresh_sandbox_attempts
        # Whether the failure is the agent author's own code: a setup script that exited
        # non-zero, or a hook that raised without a failed activity under it.
        self.authored = authored


# A failed setup script's error keeps only this tail of its output. A served Session's error
# carries it to the control plane, its API and webhooks, so a long log, or a secret printed early,
# stays out. A tool's own diagnosis, like pip's "No matching distribution found", comes last.
SANDBOX_SETUP_SCRIPT_OUTPUT_TAIL_CHARS = 2048


class SandboxSetupScriptFailedError(RuntimeError):
    """A sandbox's setup script exited non-zero. The message ends with the tail of its output.

    Every driver raises this one class. Behind Temporal, the activity failure keeps the class name
    as its type, so a host finds the failure by that name whichever driver raised it.
    """

    @classmethod
    def from_output(
        cls, sandbox: str, exit_code: int | None, output: str
    ) -> "SandboxSetupScriptFailedError":
        """The error of `sandbox`'s setup script: its exit code and the tail of its `output`."""

        output = output.strip() or "<empty output>"
        if len(output) > SANDBOX_SETUP_SCRIPT_OUTPUT_TAIL_CHARS:
            output = "..." + output[-SANDBOX_SETUP_SCRIPT_OUTPUT_TAIL_CHARS:]
        return cls(f"{sandbox} setup script failed (exit code {exit_code}): {output}")


def is_setup_script_failure(error: BaseException) -> bool:
    """Whether `error` is a failed setup script, in-process or wrapped by an activity."""

    if isinstance(error, SandboxSetupScriptFailedError):
        return True
    # Behind Temporal, the activity failure keeps only the class name as its type.
    error_type = application_error_type(error)
    if error_type is not None:
        return error_type == SandboxSetupScriptFailedError.__name__
    if is_activity_error(error):
        return error.__cause__ is not None and is_setup_script_failure(error.__cause__)
    return False


__all__ = [
    "SANDBOX_SETUP_SCRIPT_OUTPUT_TAIL_CHARS",
    "SandboxProvisioningError",
    "SandboxProvisioningProgressStage",
    "SandboxProvisioningStage",
    "SandboxSetupScriptFailedError",
    "is_setup_script_failure",
]
