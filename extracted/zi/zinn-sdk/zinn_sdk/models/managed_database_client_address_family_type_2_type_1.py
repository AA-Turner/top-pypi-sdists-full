from enum import StrEnum


class ManagedDatabaseClientAddressFamilyType2Type1(StrEnum):
    IPV4 = "ipv4"
    IPV6 = "ipv6"

    def __str__(self) -> str:
        return str(self.value)
