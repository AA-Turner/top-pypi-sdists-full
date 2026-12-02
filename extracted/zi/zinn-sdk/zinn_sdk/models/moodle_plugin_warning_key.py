from enum import StrEnum


class MoodlePluginWarningKey(StrEnum):
    FORMATTILESMODALFACTORY = "formatTilesModalFactory"
    UNSUPPORTEDBRANCH = "unsupportedBranch"

    def __str__(self) -> str:
        return str(self.value)
