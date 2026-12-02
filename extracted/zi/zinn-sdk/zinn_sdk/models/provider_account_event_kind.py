from enum import StrEnum


class ProviderAccountEventKind(StrEnum):
    CAPABILITY_LOST = "capability_lost"
    CHECKED = "checked"
    FAILED = "failed"
    POOL_EMPTY = "pool_empty"
    POOL_FULL = "pool_full"
    RECOVERED = "recovered"

    def __str__(self) -> str:
        return str(self.value)
