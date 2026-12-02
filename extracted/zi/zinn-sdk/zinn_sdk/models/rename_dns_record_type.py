from enum import StrEnum


class RenameDnsRecordType(StrEnum):
    A = "A"
    AAAA = "AAAA"

    def __str__(self) -> str:
        return str(self.value)
