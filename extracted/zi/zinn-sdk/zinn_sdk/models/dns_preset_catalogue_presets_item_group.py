from enum import StrEnum


class DnsPresetCataloguePresetsItemGroup(StrEnum):
    SITE = "site"
    VERIFICATION = "verification"

    def __str__(self) -> str:
        return str(self.value)
