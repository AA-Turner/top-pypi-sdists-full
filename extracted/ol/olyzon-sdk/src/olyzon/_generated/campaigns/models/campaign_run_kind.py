from enum import StrEnum


class CampaignRunKind(StrEnum):
    ADOPTION = "adoption"
    DEPLOY = "deploy"
    PREVIEW = "preview"
    REFRESH = "refresh"

    def __str__(self) -> str:
        return str(self.value)
