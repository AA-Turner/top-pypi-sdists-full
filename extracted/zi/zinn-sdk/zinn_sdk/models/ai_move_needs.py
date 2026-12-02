from enum import StrEnum


class AiMoveNeeds(StrEnum):
    ACCESS = "access"
    ADDRESS_IN_USE = "address_in_use"
    MAILBOXES = "mailboxes"
    REPLACE = "replace"
    REPLACE_EXISTING = "replace_existing"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
