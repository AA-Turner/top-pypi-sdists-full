from enum import StrEnum


class AdsExperimentOrigin(StrEnum):
    AUTOPILOT = "autopilot"
    CUSTOMER = "customer"

    def __str__(self) -> str:
        return str(self.value)
