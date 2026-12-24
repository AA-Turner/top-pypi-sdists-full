from enum import StrEnum


class AppStoreCreditResultStatus(StrEnum):
    ALREADY_CREDITED = "already_credited"
    CREDITED = "credited"

    def __str__(self) -> str:
        return str(self.value)
