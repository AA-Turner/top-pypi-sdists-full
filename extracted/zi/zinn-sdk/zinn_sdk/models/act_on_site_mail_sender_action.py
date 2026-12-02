from enum import StrEnum


class ActOnSiteMailSenderAction(StrEnum):
    BLOCK = "block"
    RECHECK = "recheck"
    RELEASE = "release"
    UNBLOCK = "unblock"

    def __str__(self) -> str:
        return str(self.value)
