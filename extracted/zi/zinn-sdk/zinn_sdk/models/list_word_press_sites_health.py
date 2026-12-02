from enum import StrEnum


class ListWordPressSitesHealth(StrEnum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
