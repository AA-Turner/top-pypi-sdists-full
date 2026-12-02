from enum import StrEnum


class SiteOwnVpsQuoteWebServer(StrEnum):
    LITESPEED = "litespeed"
    OPENLITESPEED = "openlitespeed"

    def __str__(self) -> str:
        return str(self.value)
