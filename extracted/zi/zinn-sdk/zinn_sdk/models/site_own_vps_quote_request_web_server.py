from enum import StrEnum


class SiteOwnVpsQuoteRequestWebServer(StrEnum):
    LITESPEED = "litespeed"
    OPENLITESPEED = "openlitespeed"

    def __str__(self) -> str:
        return str(self.value)
