from enum import StrEnum


class PublicConfirmMailRequestAction(StrEnum):
    CHANGE = "change"
    CODE = "code"
    RESEND = "resend"
    SHOW = "show"

    def __str__(self) -> str:
        return str(self.value)
