from enum import StrEnum


class CdnMinTlsVersion(StrEnum):
    VALUE_0 = "1.0"
    VALUE_1 = "1.1"
    VALUE_2 = "1.2"
    VALUE_3 = "1.3"

    def __str__(self) -> str:
        return str(self.value)
