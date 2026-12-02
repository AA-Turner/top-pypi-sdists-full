from enum import StrEnum


class AdminPlanStatus(StrEnum):
    ACTIVE = "active"
    HIDDEN = "hidden"

    def __str__(self) -> str:
        return str(self.value)
