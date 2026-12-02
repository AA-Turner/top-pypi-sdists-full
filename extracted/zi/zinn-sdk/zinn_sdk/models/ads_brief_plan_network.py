from enum import StrEnum


class AdsBriefPlanNetwork(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
