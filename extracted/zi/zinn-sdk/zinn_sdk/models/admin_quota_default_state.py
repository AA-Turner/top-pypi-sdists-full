from enum import StrEnum


class AdminQuotaDefaultState(StrEnum):
    SET = "set"
    UNLIMITED = "unlimited"
    UNSET = "unset"

    def __str__(self) -> str:
        return str(self.value)
