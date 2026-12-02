from enum import StrEnum


class OwnPluginUpdatePluginSource(StrEnum):
    CHANNEL = "channel"
    FREEMIUS = "freemius"
    SUPPLIED = "supplied"

    def __str__(self) -> str:
        return str(self.value)
