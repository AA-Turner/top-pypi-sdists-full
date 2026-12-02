from enum import StrEnum


class TurnstileAutoprotectedSiteReason(StrEnum):
    ABUSE = "abuse"
    NEW_SITE = "new_site"

    def __str__(self) -> str:
        return str(self.value)
