from enum import StrEnum


class SiteCanonicalHostApexDelivery(StrEnum):
    ALIAS = "alias"
    A_RECORDS = "a_records"
    NATIVE = "native"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
