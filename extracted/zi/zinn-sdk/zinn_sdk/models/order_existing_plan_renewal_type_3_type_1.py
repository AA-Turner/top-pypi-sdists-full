from enum import StrEnum


class OrderExistingPlanRenewalType3Type1(StrEnum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
