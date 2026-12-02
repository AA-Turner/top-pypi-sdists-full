from enum import StrEnum


class PaymentProviderProbeStatus(StrEnum):
    DEGRADED = "degraded"
    HEALTHY = "healthy"
    NEVER = "never"
    UNHEALTHY = "unhealthy"

    def __str__(self) -> str:
        return str(self.value)
