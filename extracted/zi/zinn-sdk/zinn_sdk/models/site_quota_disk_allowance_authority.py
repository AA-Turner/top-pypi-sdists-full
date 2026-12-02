from enum import StrEnum


class SiteQuotaDiskAllowanceAuthority(StrEnum):
    PER_SITE = "per_site"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
