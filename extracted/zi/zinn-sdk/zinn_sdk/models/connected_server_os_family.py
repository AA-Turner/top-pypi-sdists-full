from enum import StrEnum


class ConnectedServerOsFamily(StrEnum):
    ALMALINUX = "almalinux"
    ROCKY = "rocky"
    UBUNTU = "ubuntu"

    def __str__(self) -> str:
        return str(self.value)
