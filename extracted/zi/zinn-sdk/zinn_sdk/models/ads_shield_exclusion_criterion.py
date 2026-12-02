from enum import StrEnum


class AdsShieldExclusionCriterion(StrEnum):
    MOBILE_APPLICATION = "mobile_application"
    PLACEMENT = "placement"
    USER_INTEREST = "user_interest"
    USER_LIST = "user_list"
    VALUE_0 = ""
    YOUTUBE_CHANNEL = "youtube_channel"
    YOUTUBE_VIDEO = "youtube_video"

    def __str__(self) -> str:
        return str(self.value)
