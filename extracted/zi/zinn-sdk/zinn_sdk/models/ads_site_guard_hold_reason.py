from enum import StrEnum


class AdsSiteGuardHoldReason(StrEnum):
    DOWN = "down"
    SLOW = "slow"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
