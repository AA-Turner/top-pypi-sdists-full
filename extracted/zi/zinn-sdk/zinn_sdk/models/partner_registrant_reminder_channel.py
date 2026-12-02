from enum import StrEnum


class PartnerRegistrantReminderChannel(StrEnum):
    EMAIL = "email"
    IN_APP = "in_app"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)
