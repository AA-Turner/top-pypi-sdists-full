from enum import StrEnum


class PartnerProvenPluginReleaseEdition(StrEnum):
    LICENSED = "licensed"

    def __str__(self) -> str:
        return str(self.value)
