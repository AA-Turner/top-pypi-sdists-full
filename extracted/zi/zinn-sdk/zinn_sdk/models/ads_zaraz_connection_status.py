from enum import StrEnum


class AdsZarazConnectionStatus(StrEnum):
    NEEDS_TOKEN = "needs_token"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
