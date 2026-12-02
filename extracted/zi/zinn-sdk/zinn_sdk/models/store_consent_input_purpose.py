from enum import StrEnum


class StoreConsentInputPurpose(StrEnum):
    MARKETING = "marketing"
    UPDATES = "updates"

    def __str__(self) -> str:
        return str(self.value)
