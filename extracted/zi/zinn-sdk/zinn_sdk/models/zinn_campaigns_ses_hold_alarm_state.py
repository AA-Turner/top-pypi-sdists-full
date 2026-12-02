from enum import StrEnum


class ZinnCampaignsSesHoldAlarmState(StrEnum):
    CLEAR = "clear"
    FIRING = "firing"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
