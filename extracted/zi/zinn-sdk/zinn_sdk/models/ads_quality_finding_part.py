from enum import StrEnum


class AdsQualityFindingPart(StrEnum):
    AD = "ad"
    DESCRIPTION = "description"
    HEADLINE = "headline"
    KEYWORD = "keyword"
    PATH = "path"

    def __str__(self) -> str:
        return str(self.value)
