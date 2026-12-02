from enum import StrEnum


class CardReuse(StrEnum):
    ONCE = "once"
    SAVE_FOR_RENEWALS = "save_for_renewals"

    def __str__(self) -> str:
        return str(self.value)
