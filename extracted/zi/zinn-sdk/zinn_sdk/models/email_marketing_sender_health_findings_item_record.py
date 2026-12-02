from enum import StrEnum


class EmailMarketingSenderHealthFindingsItemRecord(StrEnum):
    BIMI = "BIMI"
    DKIM = "DKIM"
    DMARC = "DMARC"
    DNSBL = "DNSBL"
    MTA_STS = "MTA-STS"
    MX = "MX"
    PTR = "PTR"
    SPF = "SPF"
    TLS_RPT = "TLS-RPT"

    def __str__(self) -> str:
        return str(self.value)
