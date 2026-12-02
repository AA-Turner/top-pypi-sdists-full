from enum import StrEnum


class PaidResourceKind(StrEnum):
    DEDICATED_SERVER = "dedicated_server"
    LOAD_BALANCER = "load_balancer"
    OBJECT_STORAGE_BUCKET = "object_storage_bucket"
    PRIMARY_IP = "primary_ip"
    SERVER = "server"
    SNAPSHOT = "snapshot"
    VOLUME = "volume"

    def __str__(self) -> str:
        return str(self.value)
