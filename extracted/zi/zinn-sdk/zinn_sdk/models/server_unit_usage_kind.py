from enum import StrEnum


class ServerUnitUsageKind(StrEnum):
    CPU_REQUESTS_MILLICORES = "cpu_requests_millicores"
    MEMORY_REQUESTS_BYTES = "memory_requests_bytes"
    PODS = "pods"
    SITES = "sites"

    def __str__(self) -> str:
        return str(self.value)
