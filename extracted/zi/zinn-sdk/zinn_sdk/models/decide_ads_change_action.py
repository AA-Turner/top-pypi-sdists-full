from enum import StrEnum


class DecideAdsChangeAction(StrEnum):
    ALLOW_AGAIN = "allow_again"
    APPROVE = "approve"
    REJECT = "reject"
    UNDO = "undo"
    UNDO_ALLOW_AGAIN = "undo_allow_again"
    WITHDRAW = "withdraw"

    def __str__(self) -> str:
        return str(self.value)
