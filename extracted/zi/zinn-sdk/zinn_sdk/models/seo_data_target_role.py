from enum import StrEnum


class SeoDataTargetRole(StrEnum):
    COMPETITOR = "competitor"
    OWN = "own"

    def __str__(self) -> str:
        return str(self.value)
