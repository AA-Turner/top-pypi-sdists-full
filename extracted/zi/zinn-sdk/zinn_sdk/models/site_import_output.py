from enum import StrEnum


class SiteImportOutput(StrEnum):
    STATIC = "static"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
