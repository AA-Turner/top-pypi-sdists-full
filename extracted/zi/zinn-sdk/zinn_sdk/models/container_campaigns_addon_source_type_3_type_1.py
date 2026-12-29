from enum import StrEnum


class ContainerCampaignsAddonSourceType3Type1(StrEnum):
    GIT = "git"
    UPLOAD = "upload"

    def __str__(self) -> str:
        return str(self.value)
