from enum import StrEnum


class ManagedHostSoftwareComponent(StrEnum):
    ALT_PHP = "alt_php"
    IMAGE = "image"
    IMUNIFY = "imunify"
    K3S = "k3s"
    KERNEL = "kernel"
    KERNELCARE = "kernelcare"
    LITESPEED = "litespeed"
    MARIADB = "mariadb"
    OS = "os"

    def __str__(self) -> str:
        return str(self.value)
