from enum import StrEnum


class MeEmailStateStatus(StrEnum):
    BOUNCED = "bounced"
    COMPLAINED = "complained"
    OK = "ok"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
