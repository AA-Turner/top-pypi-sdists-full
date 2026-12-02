from enum import StrEnum


class SeoCruxSource(StrEnum):
    CRUX_API = "crux_api"
    PAGESPEED = "pagespeed"

    def __str__(self) -> str:
        return str(self.value)
