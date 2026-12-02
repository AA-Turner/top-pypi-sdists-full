from enum import StrEnum


class WaapModeRequestMode(StrEnum):
    BLOCK = "block"
    MONITOR = "monitor"
    OFF = "off"

    def __str__(self) -> str:
        return str(self.value)
