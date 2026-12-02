from enum import StrEnum


class ZinnCampaignsSesHoldProvider(StrEnum):
    SES = "ses"

    def __str__(self) -> str:
        return str(self.value)
