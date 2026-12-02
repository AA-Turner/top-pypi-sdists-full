from enum import StrEnum


class ListAdsChatChannelsResponse200KindsItem(StrEnum):
    SLACK = "slack"
    TEAMS = "teams"

    def __str__(self) -> str:
        return str(self.value)
