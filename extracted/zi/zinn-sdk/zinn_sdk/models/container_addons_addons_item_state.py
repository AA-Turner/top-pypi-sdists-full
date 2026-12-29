from enum import StrEnum


class ContainerAddonsAddonsItemState(StrEnum):
    AVAILABLE = "available"
    NEEDS_PAID_PLAN = "needs_paid_plan"
    ON = "on"
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
