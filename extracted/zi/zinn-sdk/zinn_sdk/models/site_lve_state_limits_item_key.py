from enum import StrEnum


class SiteLveStateLimitsItemKey(StrEnum):
    EP = "ep"
    INODES = "inodes"
    IO = "io"
    IOPS = "iops"
    NPROC = "nproc"
    PMEM = "pmem"
    SPEED = "speed"

    def __str__(self) -> str:
        return str(self.value)
