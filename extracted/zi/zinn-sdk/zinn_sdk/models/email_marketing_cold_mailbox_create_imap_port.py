from enum import IntEnum


class EmailMarketingColdMailboxCreateImapPort(IntEnum):
    VALUE_993 = 993

    def __str__(self) -> str:
        return str(self.value)
