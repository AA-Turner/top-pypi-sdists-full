from enum import StrEnum


class CampaignSegmentFieldKind(StrEnum):
    CHOICE = "choice"
    INT = "int"
    MONEY = "money"

    def __str__(self) -> str:
        return str(self.value)
