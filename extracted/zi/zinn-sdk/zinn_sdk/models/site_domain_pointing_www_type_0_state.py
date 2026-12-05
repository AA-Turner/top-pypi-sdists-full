from enum import StrEnum


class SiteDomainPointingWwwType0State(StrEnum):
    ADDING = "adding"
    CORRECTING = "correcting"
    ELSEWHERE = "elsewhere"
    MISSING = "missing"
    OK = "ok"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
