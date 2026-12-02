from enum import StrEnum


class DnsRecordType(StrEnum):
    A = "A"
    AAAA = "AAAA"
    CAA = "CAA"
    CNAME = "CNAME"
    HTTPS = "HTTPS"
    MX = "MX"
    NS = "NS"
    PTR = "PTR"
    SRV = "SRV"
    SVCB = "SVCB"
    TLSA = "TLSA"
    TXT = "TXT"

    def __str__(self) -> str:
        return str(self.value)
