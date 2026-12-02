from enum import StrEnum


class AccelerateWpStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    TRIALING = "trialing"

    def __str__(self) -> str:
        return str(self.value)
