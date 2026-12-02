from enum import StrEnum


class MailServiceInboundState(StrEnum):
    INCOMPLETE = "incomplete"
    NOT_ARRIVING = "not_arriving"
    UNCHECKED = "unchecked"
    UNKNOWN = "unknown"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
