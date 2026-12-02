from enum import StrEnum


class EmailMarketingBrandKitStatus(StrEnum):
    FAILED = "failed"
    MANUAL = "manual"
    READING = "reading"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
