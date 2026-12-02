from enum import StrEnum


class MailAllowanceSource(StrEnum):
    DOMAIN = "domain"
    FREE = "free"
    NONE = "none"
    OWN_SERVER = "own_server"
    STAFF = "staff"
    STAFF_ARRANGED = "staff_arranged"
    SUBSCRIPTION = "subscription"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
