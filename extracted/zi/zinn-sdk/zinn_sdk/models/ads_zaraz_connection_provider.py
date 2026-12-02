from enum import StrEnum


class AdsZarazConnectionProvider(StrEnum):
    CLOUDFLARE = "cloudflare"

    def __str__(self) -> str:
        return str(self.value)
