from enum import StrEnum


class AiMoveStage(StrEnum):
    AWAITING_CUTOVER = "awaiting_cutover"
    CANCELLED = "cancelled"
    CHECKING_ACCESS = "checking_access"
    CHECKING_FIT = "checking_fit"
    COPYING = "copying"
    DONE = "done"
    NEEDS_ACCESS = "needs_access"
    NEEDS_STAFF = "needs_staff"
    NEEDS_UPGRADE = "needs_upgrade"
    READY_TO_COPY = "ready_to_copy"
    RECEIVED = "received"
    VERIFYING = "verifying"

    def __str__(self) -> str:
        return str(self.value)
