from enum import StrEnum


class StartPluginGuardScanResponse202Mode(StrEnum):
    FAST = "fast"
    FULL = "full"

    def __str__(self) -> str:
        return str(self.value)
