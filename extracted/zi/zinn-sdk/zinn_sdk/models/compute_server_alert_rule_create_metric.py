from enum import StrEnum


class ComputeServerAlertRuleCreateMetric(StrEnum):
    CPU_PERCENT = "cpu_percent"
    DISK_USED_PERCENT = "disk_used_percent"
    MEMORY_USED_PERCENT = "memory_used_percent"

    def __str__(self) -> str:
        return str(self.value)
