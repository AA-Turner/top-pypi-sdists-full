from enum import StrEnum


class CdnCacheLevelReported(StrEnum):
    AGGRESSIVE = "aggressive"
    BASIC = "basic"
    BY_PARAMETERS = "by_parameters"
    PROVIDER_DEFAULT = "provider_default"
    SIMPLIFIED = "simplified"

    def __str__(self) -> str:
        return str(self.value)
