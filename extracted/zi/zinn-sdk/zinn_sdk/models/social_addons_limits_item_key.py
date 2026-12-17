from enum import StrEnum


class SocialAddonsLimitsItemKey(StrEnum):
    SOCIAL_CHANNELS = "social_channels"
    SOCIAL_USERS = "social_users"
    SOCIAL_WORKSPACES = "social_workspaces"

    def __str__(self) -> str:
        return str(self.value)
