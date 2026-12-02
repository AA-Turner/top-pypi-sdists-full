from enum import StrEnum


class SeoSiteCheckKind(StrEnum):
    CLOAK = "cloak"
    LAB = "lab"

    def __str__(self) -> str:
        return str(self.value)
