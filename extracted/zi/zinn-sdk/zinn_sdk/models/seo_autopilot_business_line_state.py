from enum import StrEnum


class SeoAutopilotBusinessLineState(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    ORDERING = "ordering"

    def __str__(self) -> str:
        return str(self.value)
