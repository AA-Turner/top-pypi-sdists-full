from enum import StrEnum


class DelegationDnsAdvice(StrEnum):
    KEEP_DNS = "keep_dns"
    NAMESERVERS = "nameservers"
    RECORDS = "records"

    def __str__(self) -> str:
        return str(self.value)
