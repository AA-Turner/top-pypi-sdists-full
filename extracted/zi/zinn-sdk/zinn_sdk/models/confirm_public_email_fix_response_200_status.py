from enum import StrEnum


class ConfirmPublicEmailFixResponse200Status(StrEnum):
    APPROVED = "approved"
    PERSON = "person"

    def __str__(self) -> str:
        return str(self.value)
