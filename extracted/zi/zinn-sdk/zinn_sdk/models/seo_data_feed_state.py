from enum import StrEnum


class SeoDataFeedState(StrEnum):
    ACTIVE = "active"
    PAUSED_CREDIT = "paused_credit"
    PAUSED_KEY = "paused_key"
    PAUSED_QUOTA = "paused_quota"
    PAUSED_USER = "paused_user"

    def __str__(self) -> str:
        return str(self.value)
