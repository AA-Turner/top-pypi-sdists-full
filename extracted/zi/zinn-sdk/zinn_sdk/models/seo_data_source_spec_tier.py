from enum import StrEnum


class SeoDataSourceSpecTier(StrEnum):
    CREDITS = "credits"
    FREE = "free"
    PRO = "pro"

    def __str__(self) -> str:
        return str(self.value)
