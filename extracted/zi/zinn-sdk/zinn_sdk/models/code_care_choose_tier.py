from enum import StrEnum


class CodeCareChooseTier(StrEnum):
    BASIC = "basic"
    PRO = "pro"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
