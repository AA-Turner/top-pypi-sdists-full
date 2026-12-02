from enum import StrEnum


class CreateAdsChatChannelBodyKind(StrEnum):
    SLACK = "slack"
    TEAMS = "teams"

    def __str__(self) -> str:
        return str(self.value)
