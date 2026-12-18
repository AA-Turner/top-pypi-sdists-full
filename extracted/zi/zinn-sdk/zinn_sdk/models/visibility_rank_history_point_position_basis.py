from enum import StrEnum


class VisibilityRankHistoryPointPositionBasis(StrEnum):
    ORGANIC = "organic"
    PAGE = "page"

    def __str__(self) -> str:
        return str(self.value)
