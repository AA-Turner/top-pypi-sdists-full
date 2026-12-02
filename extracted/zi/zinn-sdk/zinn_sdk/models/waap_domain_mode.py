from enum import StrEnum


class WaapDomainMode(StrEnum):
    BLOCK = "block"
    LOCKED = "locked"
    MONITOR = "monitor"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)
