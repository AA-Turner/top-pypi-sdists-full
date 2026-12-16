from enum import StrEnum


class PartnerSeoPlanListBrandStatus(StrEnum):
    BLOCKED = "blocked"
    FREE = "free"
    YOURS = "yours"

    def __str__(self) -> str:
        return str(self.value)
