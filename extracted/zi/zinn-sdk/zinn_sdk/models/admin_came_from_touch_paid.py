from enum import StrEnum


class AdminCameFromTouchPaid(StrEnum):
    NETWORK = "network"
    PLACEMENT = "placement"
    SOURCE = "source"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
