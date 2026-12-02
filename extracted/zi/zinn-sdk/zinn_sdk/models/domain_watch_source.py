from enum import StrEnum


class DomainWatchSource(StrEnum):
    HOSTING = "hosting"
    MANUAL = "manual"
    REGISTERED = "registered"

    def __str__(self) -> str:
        return str(self.value)
