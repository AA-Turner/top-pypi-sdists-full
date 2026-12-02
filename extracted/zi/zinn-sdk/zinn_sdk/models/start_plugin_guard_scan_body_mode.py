from enum import StrEnum


class StartPluginGuardScanBodyMode(StrEnum):
    FAST = "fast"
    FULL = "full"

    def __str__(self) -> str:
        return str(self.value)
