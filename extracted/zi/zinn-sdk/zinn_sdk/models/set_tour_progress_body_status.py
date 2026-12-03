from enum import StrEnum


class SetTourProgressBodyStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    DISMISSED = "dismissed"

    def __str__(self) -> str:
        return str(self.value)
