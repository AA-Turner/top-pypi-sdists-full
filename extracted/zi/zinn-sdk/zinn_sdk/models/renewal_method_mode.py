from enum import StrEnum


class RenewalMethodMode(StrEnum):
    AUTO = "auto"
    BY_HAND = "by_hand"

    def __str__(self) -> str:
        return str(self.value)
