from enum import StrEnum


class AdsSiteTagConsentDefault(StrEnum):
    DENIED = "denied"
    DENIED_EEA = "denied_eea"
    GRANTED = "granted"

    def __str__(self) -> str:
        return str(self.value)
