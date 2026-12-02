from enum import StrEnum


class SiteBlueprintStatus(StrEnum):
    CAPTURING = "capturing"
    FAILED = "failed"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
