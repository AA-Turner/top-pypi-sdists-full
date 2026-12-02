from enum import StrEnum


class GitHubNoticeDelivery(StrEnum):
    IN_APP = "in_app"
    ROUTED = "routed"

    def __str__(self) -> str:
        return str(self.value)
