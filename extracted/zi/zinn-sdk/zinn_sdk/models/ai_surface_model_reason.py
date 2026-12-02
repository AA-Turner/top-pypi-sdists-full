from enum import StrEnum


class AiSurfaceModelReason(StrEnum):
    CHEAPEST_PASSING = "cheapest_passing"
    OVERRIDE = "override"
    OWNER_RULING = "owner_ruling"
    UNBENCHED_FALLBACK = "unbenched_fallback"

    def __str__(self) -> str:
        return str(self.value)
