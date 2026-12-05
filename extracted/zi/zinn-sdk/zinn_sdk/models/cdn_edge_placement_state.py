from enum import StrEnum


class CdnEdgePlacementState(StrEnum):
    NEVER_PLACED = "never_placed"
    OFF = "off"
    PENDING = "pending"
    PLACED = "placed"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
