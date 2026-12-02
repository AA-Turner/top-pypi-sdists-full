from enum import StrEnum


class TransferPlatformGroupGroup(StrEnum):
    FILE = "file"
    HOSTED = "hosted"
    MARKETPLACE = "marketplace"
    SELF_HOSTED = "self_hosted"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
