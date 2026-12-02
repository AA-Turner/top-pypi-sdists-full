from enum import StrEnum


class SiteBuildStatus(StrEnum):
    DRAFTED = "drafted"
    FAILED = "failed"
    GENERATING = "generating"
    HELD = "held"
    PUBLISHED = "published"

    def __str__(self) -> str:
        return str(self.value)
