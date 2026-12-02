from enum import StrEnum


class MigrationDnsPlanBlocksItem(StrEnum):
    NO_DESTINATION_ADDRESS = "no_destination_address"
    NO_DNS_CAPTURED = "no_dns_captured"
    SOURCE_ZONE_HAS_NO_APEX_ADDRESS = "source_zone_has_no_apex_address"

    def __str__(self) -> str:
        return str(self.value)
