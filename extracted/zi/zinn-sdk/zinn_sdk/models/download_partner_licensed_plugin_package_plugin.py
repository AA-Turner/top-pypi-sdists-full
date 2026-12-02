from enum import StrEnum


class DownloadPartnerLicensedPluginPackagePlugin(StrEnum):
    PAGE_BUILDER_SANDWICH_PREMIUM = "page-builder-sandwich-premium"
    TRANZLY_PREMIUM = "tranzly-premium"

    def __str__(self) -> str:
        return str(self.value)
