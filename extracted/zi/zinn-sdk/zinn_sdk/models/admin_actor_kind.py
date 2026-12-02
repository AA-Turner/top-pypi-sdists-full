from enum import StrEnum


class AdminActorKind(StrEnum):
    APIKEY = "apikey"
    ORG = "org"
    SYSTEM = "system"
    UNKNOWN = "unknown"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
