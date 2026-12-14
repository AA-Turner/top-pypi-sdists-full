from enum import StrEnum


class SiteDomainCheckCodeType2Type1(StrEnum):
    SUBDOMAIN_NEEDS_PARENT_ZONE = "SUBDOMAIN_NEEDS_PARENT_ZONE"

    def __str__(self) -> str:
        return str(self.value)
