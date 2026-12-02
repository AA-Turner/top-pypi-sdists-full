from enum import StrEnum


class AdsSignalValuesSettingsSignalsItemKind(StrEnum):
    ACTIVATION = "activation"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
