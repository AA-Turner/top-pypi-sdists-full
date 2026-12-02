from enum import StrEnum


class AdhocChargeStatus(StrEnum):
    CANCELED = "canceled"
    COMPLETED = "completed"
    SCHEDULED = "scheduled"

    def __str__(self) -> str:
        return str(self.value)
