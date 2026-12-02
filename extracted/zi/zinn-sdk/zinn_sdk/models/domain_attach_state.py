from enum import StrEnum


class DomainAttachState(StrEnum):
    GETTING_CERTIFICATE = "getting_certificate"
    LIVE = "live"
    NAMESERVERS_ELSEWHERE = "nameservers_elsewhere"
    NOT_ATTACHED = "not_attached"
    NO_ADDRESS_RECORD = "no_address_record"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
