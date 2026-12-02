from enum import StrEnum


class SiteMakerOccupancy(StrEnum):
    EMPTY = "empty"
    OCCUPIED = "occupied"
    OURS = "ours"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
