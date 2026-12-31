from enum import StrEnum


class CampaignSheetRowsItemConsent(StrEnum):
    CONSENTED = "consented"
    DECLINED = "declined"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
