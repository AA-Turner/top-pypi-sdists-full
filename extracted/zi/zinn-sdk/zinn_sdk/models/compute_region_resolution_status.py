from enum import StrEnum


class ComputeRegionResolutionStatus(StrEnum):
    COUNTRY = "country"
    EXACT = "exact"
    NEAREST = "nearest"
    UNRECOGNISED = "unrecognised"

    def __str__(self) -> str:
        return str(self.value)
