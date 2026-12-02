from enum import StrEnum


class SiteQuotaInodesAllowanceAuthority(StrEnum):
    PER_SITE = "per_site"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
