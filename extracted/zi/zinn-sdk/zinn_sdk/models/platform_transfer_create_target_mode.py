from enum import StrEnum


class PlatformTransferCreateTargetMode(StrEnum):
    EXISTING = "existing"
    ZINN_HOSTING = "zinn_hosting"

    def __str__(self) -> str:
        return str(self.value)
