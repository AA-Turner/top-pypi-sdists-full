from enum import StrEnum


class TicketTriageConfidence(StrEnum):
    HIGH = "high"
    LOW = "low"
    MEDIUM = "medium"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
