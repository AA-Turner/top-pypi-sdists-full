from enum import StrEnum


class PrincipalAccountRestrictionsItemReason(StrEnum):
    PAST_DUE = "past_due"
    SUSPENDED = "suspended"

    def __str__(self) -> str:
        return str(self.value)
