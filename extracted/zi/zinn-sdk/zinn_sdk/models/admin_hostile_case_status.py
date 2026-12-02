from enum import StrEnum


class AdminHostileCaseStatus(StrEnum):
    CONTAINED = "contained"
    DISMISSED = "dismissed"
    FLAGGED = "flagged"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
