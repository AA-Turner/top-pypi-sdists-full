from enum import StrEnum


class AiMoveIntakeApproxSize(StrEnum):
    OVER_50GB = "over_50gb"
    UNDER_1GB = "under_1gb"
    UNKNOWN = "unknown"
    VALUE_1 = "1_10gb"
    VALUE_2 = "10_50gb"

    def __str__(self) -> str:
        return str(self.value)
