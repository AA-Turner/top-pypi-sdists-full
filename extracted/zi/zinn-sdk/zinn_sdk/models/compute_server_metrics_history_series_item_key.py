from enum import StrEnum


class ComputeServerMetricsHistorySeriesItemKey(StrEnum):
    CPU_PERCENT = "cpu_percent"
    DISK_READ_BPS = "disk_read_bps"
    DISK_USED_PERCENT = "disk_used_percent"
    DISK_WRITE_BPS = "disk_write_bps"
    MEMORY_USED_PERCENT = "memory_used_percent"
    NETWORK_IN_BPS = "network_in_bps"
    NETWORK_OUT_BPS = "network_out_bps"

    def __str__(self) -> str:
        return str(self.value)
