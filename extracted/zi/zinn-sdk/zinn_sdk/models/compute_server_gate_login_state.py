from enum import StrEnum


class ComputeServerGateLoginState(StrEnum):
    CURRENT = "current"
    REENROL_REQUIRED = "reenrol_required"
    ROTATING = "rotating"

    def __str__(self) -> str:
        return str(self.value)
