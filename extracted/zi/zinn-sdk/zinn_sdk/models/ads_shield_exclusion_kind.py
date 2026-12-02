from enum import StrEnum


class AdsShieldExclusionKind(StrEnum):
    AUDIENCE = "audience"
    IP = "ip"
    PLACEMENT = "placement"

    def __str__(self) -> str:
        return str(self.value)
