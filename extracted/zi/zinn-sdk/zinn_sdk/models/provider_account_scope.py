from enum import StrEnum


class ProviderAccountScope(StrEnum):
    ORG = "org"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
