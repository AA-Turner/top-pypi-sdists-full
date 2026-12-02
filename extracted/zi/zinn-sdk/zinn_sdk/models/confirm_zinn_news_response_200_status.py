from enum import StrEnum


class ConfirmZinnNewsResponse200Status(StrEnum):
    ALREADY = "already"
    CONFIRMED = "confirmed"

    def __str__(self) -> str:
        return str(self.value)
