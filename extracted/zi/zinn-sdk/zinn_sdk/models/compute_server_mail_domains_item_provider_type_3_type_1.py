from enum import StrEnum


class ComputeServerMailDomainsItemProviderType3Type1(StrEnum):
    CUSTOM = "custom"
    GOOGLE_WORKSPACE = "google_workspace"
    MICROSOFT_365 = "microsoft_365"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
