from enum import StrEnum


class AdminOrphanDebitResolveRequestAction(StrEnum):
    APPLY = "apply"
    GIVE_BACK = "give_back"

    def __str__(self) -> str:
        return str(self.value)
