from enum import StrEnum


class AdsSocialAccountsItemLeversItemState(StrEnum):
    ELSEWHERE = "elsewhere"
    JUDGED = "judged"
    NOT_OFFERED = "not_offered"

    def __str__(self) -> str:
        return str(self.value)
