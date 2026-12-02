from enum import StrEnum


class ListProviderAccountsScope(StrEnum):
    ORG = "org"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
