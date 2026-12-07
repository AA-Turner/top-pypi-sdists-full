from enum import StrEnum


class MailboxArchiveState(StrEnum):
    OFF = "off"
    ON = "on"
    STOPPED = "stopped"

    def __str__(self) -> str:
        return str(self.value)
