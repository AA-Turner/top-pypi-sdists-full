from enum import StrEnum


class SiteCreateCanonicalHost(StrEnum):
    APEX = "apex"
    WWW = "www"

    def __str__(self) -> str:
        return str(self.value)
