from enum import StrEnum


class PluginPackageCreateSource(StrEnum):
    UPLOAD = "upload"
    URL = "url"
    WP_ORG = "wp_org"

    def __str__(self) -> str:
        return str(self.value)
