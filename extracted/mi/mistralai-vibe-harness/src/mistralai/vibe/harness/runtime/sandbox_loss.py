"""Portable classification and model wording for confirmed managed-Sandbox loss."""

SANDBOX_LOST_ERROR_TYPE = "WorkflowSandboxLostError"
SANDBOX_CANNOT_START_COMMANDS_DETAIL = "sandbox_cannot_start_commands"
"""In the details of a loss's activity failure: the Sandbox still exists, but no command can start
in it, so its owner deletes it. The failure keeps the loss's type, so a build that does not read the
detail still handles it as a loss."""
SANDBOX_CANNOT_START_REASON_DETAIL = "sandbox_cannot_start_reason:"
"""Prefixes the reason a loss that cannot start commands gives, when it gives one, in one more
detail of its activity failure, such as ``sandbox_cannot_start_reason:stopped``. A build that does
not read it ignores it."""
_SANDBOX_LOST_CONTEXT = (
    "The sandbox workspace no longer exists. Its files and running processes are gone. "
    "If this call reached the sandbox before it was lost, effects outside the sandbox may have "
    "taken place."
)
SANDBOX_LOST_MESSAGE = (
    f"{_SANDBOX_LOST_CONTEXT} "
    "Sandbox-backed operations are unavailable until the sandbox is replaced."
)
SANDBOX_REPLACEMENT_PENDING_MESSAGE = (
    f"{_SANDBOX_LOST_CONTEXT} "
    "The next sandbox operation creates a new workspace and reruns its setup."
)
# The worker holding a worker-local sandbox never took the call: nothing ran, and the old
# workspace may still exist on that machine, so promise neither its loss nor its files.
_SANDBOX_UNREACHED_CONTEXT = (
    "The worker that held the sandbox did not take this call in time, so the call did not run. "
    "The sandbox is treated as lost."
)


class SandboxLostError(RuntimeError):
    """A host-neutral operation failed because its managed Sandbox no longer exists."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


def sandbox_lost_message(
    *,
    replaces_on_loss: bool,
    replacement_instruction: str | None = None,
    before_start: bool = False,
) -> str:
    """Describe confirmed loss without promising a replacement the caller cannot trigger.

    `before_start` describes a call that never reached the sandbox, as when its worker stopped.
    """

    if before_start:
        if not replaces_on_loss:
            return (
                f"{_SANDBOX_UNREACHED_CONTEXT} "
                "Sandbox-backed operations are unavailable until the sandbox is replaced."
            )
        return (
            f"{_SANDBOX_UNREACHED_CONTEXT} The next sandbox operation sets the sandbox up again "
            "on a running worker and reruns its setup; files from before may be missing."
        )
    if not replaces_on_loss:
        return SANDBOX_LOST_MESSAGE
    if replacement_instruction is not None:
        return f"{_SANDBOX_LOST_CONTEXT} {replacement_instruction}"
    return SANDBOX_REPLACEMENT_PENDING_MESSAGE


def is_sandbox_lost_error(error: BaseException) -> bool:
    """Whether an exception or serialized activity cause is confirmed Sandbox loss."""

    # Duck-typed so host-neutral callers never import Temporal.
    failure = getattr(getattr(error, "failure", None), "cause", None)
    if (
        getattr(getattr(failure, "application_failure_info", None), "type", None)
        == SANDBOX_LOST_ERROR_TYPE
    ):
        return True

    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if (
            isinstance(current, SandboxLostError)
            or type(current).__name__ == SANDBOX_LOST_ERROR_TYPE
            or getattr(current, "type", None) == SANDBOX_LOST_ERROR_TYPE
        ):
            return True
        # Only explicit causes: an unrelated error raised while handling a loss is not a loss.
        current = current.__cause__
    return False


def sandbox_loss_details(error: BaseException) -> tuple[str, ...]:
    """The details of the failure ``error`` leaves an activity as: Temporal keeps a failure's
    type and details, not its attributes, so a loss that cannot start commands says so here, and
    why when it knows."""

    if getattr(error, "cannot_start_commands", False) is not True:
        return ()
    reason = getattr(error, "cannot_start_reason", None)
    if reason is None:
        return (SANDBOX_CANNOT_START_COMMANDS_DETAIL,)
    return (SANDBOX_CANNOT_START_COMMANDS_DETAIL, f"{SANDBOX_CANNOT_START_REASON_DETAIL}{reason}")


def is_sandbox_cannot_start_commands_error(error: BaseException) -> bool:
    """Whether a Sandbox loss says the Sandbox still exists but can start no command.

    In process, the loss carries ``cannot_start_commands``; from an activity, its failure keeps the
    loss's type and carries ``SANDBOX_CANNOT_START_COMMANDS_DETAIL`` in its details.
    """

    return SANDBOX_CANNOT_START_COMMANDS_DETAIL in _carried_loss_details(error)


def sandbox_cannot_start_reason(error: BaseException) -> str | None:
    """Why a Sandbox loss says no command can start in the Sandbox (``"full"``, ``"stopped"``), or
    None when it says nothing, as a build that gives no reason."""

    for detail in _carried_loss_details(error):
        if isinstance(detail, str) and detail.startswith(SANDBOX_CANNOT_START_REASON_DETAIL):
            return detail.removeprefix(SANDBOX_CANNOT_START_REASON_DETAIL)
    return None


def _carried_loss_details(error: BaseException) -> tuple[object, ...]:
    """The details of the first loss in ``error``'s chain that says what it carries: an in-process
    loss's, as an activity would carry them, or an activity failure's own."""

    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if getattr(current, "cannot_start_commands", False) is True:
            return sandbox_loss_details(current)
        if getattr(current, "type", None) == SANDBOX_LOST_ERROR_TYPE:
            details = getattr(current, "details", ())
            return tuple(details) if isinstance(details, tuple | list) else ()
        current = current.__cause__
    return ()


__all__ = [
    "SANDBOX_CANNOT_START_COMMANDS_DETAIL",
    "SANDBOX_CANNOT_START_REASON_DETAIL",
    "SANDBOX_LOST_ERROR_TYPE",
    "SANDBOX_LOST_MESSAGE",
    "SANDBOX_REPLACEMENT_PENDING_MESSAGE",
    "SandboxLostError",
    "is_sandbox_cannot_start_commands_error",
    "is_sandbox_lost_error",
    "sandbox_cannot_start_reason",
    "sandbox_loss_details",
    "sandbox_lost_message",
]
