from enum import StrEnum


class ActOnAdminPrivacyRequestAction(StrEnum):
    CANCEL = "cancel"
    EXPEDITE = "expedite"

    def __str__(self) -> str:
        return str(self.value)
