from enum import StrEnum


class SiteCanonicalHostUpdateCanonicalHost(StrEnum):
    APEX = "apex"
    WWW = "www"

    def __str__(self) -> str:
        return str(self.value)
