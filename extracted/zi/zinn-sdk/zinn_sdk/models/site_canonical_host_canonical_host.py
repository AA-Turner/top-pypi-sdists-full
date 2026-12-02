from enum import StrEnum


class SiteCanonicalHostCanonicalHost(StrEnum):
    APEX = "apex"
    WWW = "www"

    def __str__(self) -> str:
        return str(self.value)
