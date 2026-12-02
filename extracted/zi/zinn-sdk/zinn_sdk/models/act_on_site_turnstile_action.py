from enum import StrEnum


class ActOnSiteTurnstileAction(StrEnum):
    CHECK = "check"
    DISABLE = "disable"
    ENABLE = "enable"

    def __str__(self) -> str:
        return str(self.value)
