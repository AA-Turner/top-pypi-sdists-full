from enum import StrEnum


class AdsCampaignOfferingSource(StrEnum):
    AUTO = "auto"
    LAUNCH = "launch"
    PERSON = "person"

    def __str__(self) -> str:
        return str(self.value)
