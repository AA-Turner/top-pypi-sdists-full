from enum import StrEnum


class HostingCodeOfferInterval(StrEnum):
    ANNUAL = "annual"

    def __str__(self) -> str:
        return str(self.value)
