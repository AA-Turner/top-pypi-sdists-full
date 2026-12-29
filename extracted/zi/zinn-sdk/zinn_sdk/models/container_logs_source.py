from enum import StrEnum


class ContainerLogsSource(StrEnum):
    KEPT = "kept"
    LIVE = "live"

    def __str__(self) -> str:
        return str(self.value)
