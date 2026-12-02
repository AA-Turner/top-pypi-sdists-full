from enum import StrEnum


class EstimateSeoDataFeedSource(StrEnum):
    AHREFS = "ahrefs"
    AHREFS_FREE = "ahrefs_free"
    MAJESTIC = "majestic"
    MOZ = "moz"
    OPENPAGERANK = "openpagerank"
    SEMRUSH = "semrush"
    SE_RANKING = "se_ranking"
    ZINN_AUTHORITY = "zinn_authority"

    def __str__(self) -> str:
        return str(self.value)
