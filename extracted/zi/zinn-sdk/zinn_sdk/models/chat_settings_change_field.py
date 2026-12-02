from enum import StrEnum


class ChatSettingsChangeField(StrEnum):
    ACCENT_COLOUR = "accent_colour"
    BUSINESS_HOURS = "business_hours"
    CANNED_REPLY = "canned_reply"
    GREETING = "greeting"
    HIDE_BRANDING = "hide_branding"
    LOGO = "logo"
    POSITION = "position"
    TEAM_NAME = "team_name"

    def __str__(self) -> str:
        return str(self.value)
