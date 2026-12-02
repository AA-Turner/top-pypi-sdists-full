from enum import StrEnum


class NoticeSource(StrEnum):
    OPERATOR = "operator"
    SYSTEM = "system"

    def __str__(self) -> str:
        return str(self.value)
