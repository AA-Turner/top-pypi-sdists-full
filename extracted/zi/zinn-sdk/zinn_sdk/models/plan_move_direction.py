from enum import StrEnum


class PlanMoveDirection(StrEnum):
    CURRENT = "current"
    DOWNGRADE = "downgrade"
    UPGRADE = "upgrade"

    def __str__(self) -> str:
        return str(self.value)
