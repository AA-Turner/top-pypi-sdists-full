from enum import StrEnum

class ListReleasesStatus(StrEnum):
    PRERELEASE = "prerelease"
    PUBLISHED = "published"

    def __str__(self) -> str:
        return str(self.value)
