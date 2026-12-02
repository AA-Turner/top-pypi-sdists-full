from enum import StrEnum


class ContentCampaignTargetsKind(StrEnum):
    SITES = "sites"
    SITE_GROUP = "site_group"

    def __str__(self) -> str:
        return str(self.value)
