from enum import StrEnum


class DecideSocialPostApprovalBodyAction(StrEnum):
    APPROVE = "approve"
    COMMENT = "comment"
    REJECT = "reject"
    RESUBMIT = "resubmit"

    def __str__(self) -> str:
        return str(self.value)
