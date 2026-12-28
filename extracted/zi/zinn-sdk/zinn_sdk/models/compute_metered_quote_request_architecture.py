from enum import StrEnum


class ComputeMeteredQuoteRequestArchitecture(StrEnum):
    ARM = "arm"
    VALUE_0 = ""
    X86 = "x86"

    def __str__(self) -> str:
        return str(self.value)
