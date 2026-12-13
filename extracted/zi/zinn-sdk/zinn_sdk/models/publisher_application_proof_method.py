from enum import StrEnum


class PublisherApplicationProofMethod(StrEnum):
    DNS_TXT = "dns_txt"
    FILE = "file"

    def __str__(self) -> str:
        return str(self.value)
