from enum import StrEnum


class SiteModePreviewRequestLayoutItem(StrEnum):
    COUNTDOWN = "countdown"
    HEADLINE = "headline"
    LOGO = "logo"
    MESSAGE = "message"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
