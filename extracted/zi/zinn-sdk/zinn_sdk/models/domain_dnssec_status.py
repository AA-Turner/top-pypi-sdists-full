from enum import StrEnum


class DomainDnssecStatus(StrEnum):
    AWAITING_DS = "awaiting_ds"
    DISABLING = "disabling"
    ENABLING = "enabling"
    FAILED = "failed"
    OFF = "off"
    ON = "on"

    def __str__(self) -> str:
        return str(self.value)
