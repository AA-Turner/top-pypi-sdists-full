from enum import StrEnum


class CreateConnectedServerBodyOsFamily(StrEnum):
    ALMALINUX = "almalinux"
    ROCKY = "rocky"
    UBUNTU = "ubuntu"

    def __str__(self) -> str:
        return str(self.value)
