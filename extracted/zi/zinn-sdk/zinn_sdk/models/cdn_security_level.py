from enum import StrEnum


class CdnSecurityLevel(StrEnum):
    ESSENTIALLY_OFF = "essentially_off"
    HIGH = "high"
    LOW = "low"
    MEDIUM = "medium"
    OFF = "off"
    UNDER_ATTACK = "under_attack"

    def __str__(self) -> str:
        return str(self.value)
