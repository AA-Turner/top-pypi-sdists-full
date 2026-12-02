from enum import StrEnum


class TaxReturnFilingCreateReturnType(StrEnum):
    NON_UNION_OSS = "non_union_oss"
    UK_VAT = "uk_vat"

    def __str__(self) -> str:
        return str(self.value)
