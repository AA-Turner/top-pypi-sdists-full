from enum import StrEnum


class ConnectionProviderDescriptorTargetsItem(StrEnum):
    CDN = "cdn"
    PAGES = "pages"

    def __str__(self) -> str:
        return str(self.value)
