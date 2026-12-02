from enum import StrEnum


class PluginReleasePublishUploadDistribution(StrEnum):
    APP_ONLY = "app-only"
    LICENSED = "licensed"
    PUBLIC = "public"

    def __str__(self) -> str:
        return str(self.value)
