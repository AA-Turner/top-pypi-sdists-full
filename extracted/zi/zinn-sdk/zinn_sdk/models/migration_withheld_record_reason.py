from enum import StrEnum


class MigrationWithheldRecordReason(StrEnum):
    NO_IPV6_DESTINATION = "no_ipv6_destination"
    SOURCE_NAMESERVERS = "source_nameservers"

    def __str__(self) -> str:
        return str(self.value)
