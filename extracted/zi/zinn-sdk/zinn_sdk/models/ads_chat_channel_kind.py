from enum import StrEnum


class AdsChatChannelKind(StrEnum):
    SLACK = "slack"
    TEAMS = "teams"

    def __str__(self) -> str:
        return str(self.value)
