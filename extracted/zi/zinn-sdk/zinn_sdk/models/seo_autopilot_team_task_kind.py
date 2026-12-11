from enum import StrEnum


class SeoAutopilotTeamTaskKind(StrEnum):
    CAPTCHA = "captcha"
    MANUAL = "manual"
    PHONE_CODE = "phone_code"
    POSTCARD = "postcard"

    def __str__(self) -> str:
        return str(self.value)
