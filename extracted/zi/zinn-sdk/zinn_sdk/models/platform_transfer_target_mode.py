from enum import StrEnum


class PlatformTransferTargetMode(StrEnum):
    EXISTING = "existing"
    ZINN_HOSTING = "zinn_hosting"

    def __str__(self) -> str:
        return str(self.value)
