from enum import StrEnum

class ListMilestonesSort(StrEnum):
    DUE = "due"
    PROGRESS = "progress"
    REPO = "repo"
    UPDATED = "updated"

    def __str__(self) -> str:
        return str(self.value)
