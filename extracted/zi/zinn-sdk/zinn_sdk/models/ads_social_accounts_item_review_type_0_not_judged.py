from enum import StrEnum


class AdsSocialAccountsItemReviewType0NotJudged(StrEnum):
    NO_SPEND = "no_spend"
    NO_TRACKING = "no_tracking"
    UNREADABLE = "unreadable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
