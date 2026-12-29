from enum import StrEnum


class ContainerCampaignsAddonState(StrEnum):
    AVAILABLE = "available"
    BLOCKED = "blocked"
    DEPLOYING = "deploying"
    NOT_ON_PAGE = "not_on_page"
    NO_ANSWER = "no_answer"
    ON = "on"

    def __str__(self) -> str:
        return str(self.value)
