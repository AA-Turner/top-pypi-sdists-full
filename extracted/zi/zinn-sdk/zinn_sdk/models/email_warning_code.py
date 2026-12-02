from enum import StrEnum


class EmailWarningCode(StrEnum):
    MAILBOX_FULL = "mailbox_full"

    def __str__(self) -> str:
        return str(self.value)
