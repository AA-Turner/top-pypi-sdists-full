from enum import StrEnum


class ListConnectedServersResponse200OfferedOsItem(StrEnum):
    ALMALINUX = "almalinux"
    ROCKY = "rocky"
    UBUNTU = "ubuntu"

    def __str__(self) -> str:
        return str(self.value)
