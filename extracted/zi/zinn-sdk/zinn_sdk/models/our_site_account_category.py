from enum import StrEnum


class OurSiteAccountCategory(StrEnum):
    CDN = "cdn"
    DNS = "dns"

    def __str__(self) -> str:
        return str(self.value)
