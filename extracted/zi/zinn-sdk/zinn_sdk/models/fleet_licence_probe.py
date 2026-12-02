from enum import StrEnum


class FleetLicenceProbe(StrEnum):
    INVALID = "invalid"
    TRIAL = "trial"
    UNKNOWN = "unknown"
    VALID = "valid"

    def __str__(self) -> str:
        return str(self.value)
