from enum import StrEnum


class CallerIdentityKind(StrEnum):
    ORG = "org"
    SERVICE = "service"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
