from enum import StrEnum


class MailForwarderKind(StrEnum):
    CATCHALL = "catchall"
    MAILBOX = "mailbox"
    WILDCARD = "wildcard"

    def __str__(self) -> str:
        return str(self.value)
