from enum import StrEnum


class AdsZarazDriftItemArea(StrEnum):
    CONSENT = "consent"
    PURPOSE = "purpose"
    SETTING = "setting"
    TOOL = "tool"
    TRIGGER = "trigger"
    VARIABLE = "variable"

    def __str__(self) -> str:
        return str(self.value)
