from enum import StrEnum


class StaffAllowlistEntryKind(StrEnum):
    EMAIL = "email"
    EMAIL_DOMAIN = "email_domain"

    def __str__(self) -> str:
        return str(self.value)
