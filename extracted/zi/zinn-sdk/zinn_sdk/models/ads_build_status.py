from enum import StrEnum


class AdsBuildStatus(StrEnum):
    BUILDING = "building"
    FAILED = "failed"
    LAUNCHED = "launched"
    READY = "ready"
    SCANNED = "scanned"
    SCANNING = "scanning"

    def __str__(self) -> str:
        return str(self.value)
