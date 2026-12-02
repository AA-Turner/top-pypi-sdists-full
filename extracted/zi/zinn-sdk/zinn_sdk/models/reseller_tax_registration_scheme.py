from enum import StrEnum


class ResellerTaxRegistrationScheme(StrEnum):
    FLAT_RATE = "flat_rate"
    NON_UNION_OSS = "non_union_oss"
    OSS = "oss"
    STANDARD = "standard"

    def __str__(self) -> str:
        return str(self.value)
