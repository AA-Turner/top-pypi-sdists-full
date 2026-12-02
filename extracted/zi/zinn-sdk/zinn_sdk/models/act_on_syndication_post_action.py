from enum import StrEnum


class ActOnSyndicationPostAction(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    RETRY = "retry"

    def __str__(self) -> str:
        return str(self.value)
