from enum import StrEnum


class PublicConfirmMailRequestAction(StrEnum):
    CHANGE = "change"
    RESEND = "resend"
    SHOW = "show"

    def __str__(self) -> str:
        return str(self.value)
