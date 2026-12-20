from enum import StrEnum


class SiteMailSenderSwitchMode(StrEnum):
    BYO = "byo"
    OWN = "own"
    PLATFORM = "platform"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
