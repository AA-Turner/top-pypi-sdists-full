from enum import StrEnum


class MozVendorUsageAdviceAction(StrEnum):
    STAY = "stay"
    UNKNOWN = "unknown"
    UPGRADE = "upgrade"

    def __str__(self) -> str:
        return str(self.value)
