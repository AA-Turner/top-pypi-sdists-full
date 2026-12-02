from enum import StrEnum


class AdminTicketDetailNotifiedKind(StrEnum):
    INVITEE = "invitee"
    MEMBERS = "members"
    NOBODY = "nobody"

    def __str__(self) -> str:
        return str(self.value)
