from enum import StrEnum


class ServerUsageSupplier(StrEnum):
    HETZNER_CLOUD = "hetzner_cloud"
    HETZNER_ROBOT = "hetzner_robot"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
