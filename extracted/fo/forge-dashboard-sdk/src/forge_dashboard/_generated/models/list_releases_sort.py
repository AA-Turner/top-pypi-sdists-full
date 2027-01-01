from enum import StrEnum

class ListReleasesSort(StrEnum):
    NEWEST = "newest"
    REPOSITORY = "repository"

    def __str__(self) -> str:
        return str(self.value)
