from enum import StrEnum


class SeoCruxFormFactor(StrEnum):
    DESKTOP = "desktop"
    PHONE = "phone"

    def __str__(self) -> str:
        return str(self.value)
