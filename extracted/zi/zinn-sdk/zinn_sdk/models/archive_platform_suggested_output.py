from enum import StrEnum


class ArchivePlatformSuggestedOutput(StrEnum):
    STATIC = "static"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
