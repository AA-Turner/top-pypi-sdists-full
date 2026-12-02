from enum import StrEnum


class CdnTier(StrEnum):
    BYO = "byo"
    ENTERPRISE = "enterprise"
    FREE = "free"
    OFF = "off"
    PASSTHROUGH = "passthrough"
    PREMIUM = "premium"

    def __str__(self) -> str:
        return str(self.value)
