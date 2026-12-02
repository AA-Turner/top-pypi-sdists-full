from enum import StrEnum


class CodeCarePlanTier(StrEnum):
    BASIC = "basic"
    PRO = "pro"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
