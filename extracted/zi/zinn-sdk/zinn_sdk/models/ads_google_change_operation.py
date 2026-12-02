from enum import StrEnum


class AdsGoogleChangeOperation(StrEnum):
    CREATE = "CREATE"
    REMOVE = "REMOVE"
    UPDATE = "UPDATE"

    def __str__(self) -> str:
        return str(self.value)
