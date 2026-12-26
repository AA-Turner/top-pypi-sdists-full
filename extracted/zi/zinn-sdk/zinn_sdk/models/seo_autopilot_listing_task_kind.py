from enum import StrEnum


class SeoAutopilotListingTaskKind(StrEnum):
    CAPTCHA = "captcha"
    CAPTCHA_SOLVE = "captcha_solve"
    MANUAL = "manual"
    PHONE_CODE = "phone_code"
    POSTCARD = "postcard"

    def __str__(self) -> str:
        return str(self.value)
