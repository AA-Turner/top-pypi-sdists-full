from enum import StrEnum


class GetSeoCruxFormFactor(StrEnum):
    DESKTOP = "desktop"
    PHONE = "phone"

    def __str__(self) -> str:
        return str(self.value)
