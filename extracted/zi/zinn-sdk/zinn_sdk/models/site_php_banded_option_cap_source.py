from enum import StrEnum


class SitePhpBandedOptionCapSource(StrEnum):
    PLAN = "plan"
    SERVER = "server"

    def __str__(self) -> str:
        return str(self.value)
