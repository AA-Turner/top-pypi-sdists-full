from enum import StrEnum


class SocialApprovalPostHistoryItemAction(StrEnum):
    APPROVE = "approve"
    COMMENT = "comment"
    REJECT = "reject"

    def __str__(self) -> str:
        return str(self.value)
