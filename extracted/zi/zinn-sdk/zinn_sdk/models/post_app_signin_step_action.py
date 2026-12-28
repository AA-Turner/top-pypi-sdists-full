from enum import StrEnum


class PostAppSigninStepAction(StrEnum):
    CHECK = "check"
    LINK = "link"
    RENEW = "renew"
    REPORT = "report"
    SIGNIN = "signin"
    SIGNOUT = "signout"

    def __str__(self) -> str:
        return str(self.value)
