from enum import StrEnum


class ContentTargetFacetsSuitability(StrEnum):
    BLOCKED = "blocked"
    NEEDS_SETUP = "needs_setup"
    READY = "ready"
    UNKNOWN = "unknown"
    UNSUITABLE = "unsuitable"

    def __str__(self) -> str:
        return str(self.value)
