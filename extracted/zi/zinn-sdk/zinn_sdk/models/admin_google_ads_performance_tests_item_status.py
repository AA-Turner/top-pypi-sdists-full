from enum import StrEnum


class AdminGoogleAdsPerformanceTestsItemStatus(StrEnum):
    ENDED = "ended"
    EXTENDED = "extended"
    KEPT = "kept"
    RUNNING = "running"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)
