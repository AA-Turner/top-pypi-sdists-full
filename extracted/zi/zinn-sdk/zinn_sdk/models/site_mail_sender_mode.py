from enum import StrEnum


class SiteMailSenderMode(StrEnum):
    BYO = "byo"
    OWN = "own"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
