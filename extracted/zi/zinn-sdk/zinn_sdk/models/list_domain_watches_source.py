from enum import StrEnum


class ListDomainWatchesSource(StrEnum):
    HOSTING = "hosting"
    MANUAL = "manual"
    REGISTERED = "registered"

    def __str__(self) -> str:
        return str(self.value)
