from enum import StrEnum


class ContainerAddonsAddonsItemKey(StrEnum):
    ADS = "ads"
    CAMPAIGNS = "campaigns"
    DATABASES = "databases"
    SOCIAL = "social"
    UPTIME = "uptime"

    def __str__(self) -> str:
        return str(self.value)
