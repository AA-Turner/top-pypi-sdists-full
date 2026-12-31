from enum import StrEnum


class ClientPortalLinkEndedByType2Type1(StrEnum):
    EXPIRED = "expired"
    REVOKED = "revoked"
    UNUSED = "unused"

    def __str__(self) -> str:
        return str(self.value)
