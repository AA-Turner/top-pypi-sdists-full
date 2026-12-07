from enum import StrEnum


class SiteRegionMoveDnsRecordType0Type(StrEnum):
    A = "A"
    AAAA = "AAAA"
    CNAME = "CNAME"

    def __str__(self) -> str:
        return str(self.value)
