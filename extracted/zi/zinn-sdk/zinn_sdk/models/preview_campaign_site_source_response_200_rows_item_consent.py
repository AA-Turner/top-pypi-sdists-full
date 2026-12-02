from enum import StrEnum


class PreviewCampaignSiteSourceResponse200RowsItemConsent(StrEnum):
    CONSENTED = "consented"
    DECLINED = "declined"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
