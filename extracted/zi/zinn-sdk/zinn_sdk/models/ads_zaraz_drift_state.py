from enum import StrEnum


class AdsZarazDriftState(StrEnum):
    BOTH = "both"
    EDITED_IN_CLOUDFLARE = "edited_in_cloudflare"
    HUB_AHEAD = "hub_ahead"
    IN_SYNC = "in_sync"
    NOT_INSTALLED = "not_installed"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
