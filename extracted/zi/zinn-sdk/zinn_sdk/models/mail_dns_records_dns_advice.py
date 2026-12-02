from enum import StrEnum


class MailDnsRecordsDnsAdvice(StrEnum):
    KEEP_DNS = "keep_dns"
    NAMESERVERS = "nameservers"
    RECORDS = "records"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
