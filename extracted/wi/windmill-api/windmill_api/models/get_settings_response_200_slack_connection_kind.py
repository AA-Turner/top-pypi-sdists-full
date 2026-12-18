from enum import Enum


class GetSettingsResponse200SlackConnectionKind(str, Enum):
    INSTANCE = "instance"
    OWN = "own"
    UNCONFIRMED = "unconfirmed"

    def __str__(self) -> str:
        return str(self.value)
