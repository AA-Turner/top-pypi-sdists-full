from enum import StrEnum


class CodeCareStateTier(StrEnum):
    BASIC = "basic"
    PRO = "pro"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
