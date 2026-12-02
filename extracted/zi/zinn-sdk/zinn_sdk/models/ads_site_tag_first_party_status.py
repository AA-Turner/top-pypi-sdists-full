from enum import StrEnum


class AdsSiteTagFirstPartyStatus(StrEnum):
    FAILED = "failed"
    NEEDS_TOKEN = "needs_token"
    OFF = "off"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
