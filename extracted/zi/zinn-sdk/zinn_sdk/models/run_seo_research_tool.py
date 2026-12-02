from enum import StrEnum


class RunSeoResearchTool(StrEnum):
    DOMAIN = "domain"
    GAP = "gap"
    KEYWORDS = "keywords"

    def __str__(self) -> str:
        return str(self.value)
