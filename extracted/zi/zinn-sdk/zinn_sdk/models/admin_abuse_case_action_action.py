from enum import StrEnum


class AdminAbuseCaseActionAction(StrEnum):
    BAN = "ban"
    UNBAN = "unban"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
