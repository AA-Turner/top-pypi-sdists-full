from enum import StrEnum


class MoodleBranchPinSource(StrEnum):
    CUSTOMER_FOLLOW = "customer_follow"
    CUSTOMER_PIN = "customer_pin"
    FOLLOW = "follow"
    PLUGINS = "plugins"

    def __str__(self) -> str:
        return str(self.value)
