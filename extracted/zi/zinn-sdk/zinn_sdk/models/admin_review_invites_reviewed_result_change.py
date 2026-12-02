from enum import StrEnum


class AdminReviewInvitesReviewedResultChange(StrEnum):
    CLEARED = "cleared"
    TICKED = "ticked"
    UNCHANGED = "unchanged"

    def __str__(self) -> str:
        return str(self.value)
