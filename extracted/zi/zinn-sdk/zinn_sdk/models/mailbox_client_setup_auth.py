from enum import StrEnum


class MailboxClientSetupAuth(StrEnum):
    PASSWORD = "password"

    def __str__(self) -> str:
        return str(self.value)
