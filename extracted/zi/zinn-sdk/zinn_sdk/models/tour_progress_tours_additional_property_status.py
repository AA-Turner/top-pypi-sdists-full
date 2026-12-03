from enum import StrEnum


class TourProgressToursAdditionalPropertyStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    DISMISSED = "dismissed"

    def __str__(self) -> str:
        return str(self.value)
