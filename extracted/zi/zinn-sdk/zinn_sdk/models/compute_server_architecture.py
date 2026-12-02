from enum import StrEnum


class ComputeServerArchitecture(StrEnum):
    ARM = "arm"
    X86 = "x86"

    def __str__(self) -> str:
        return str(self.value)
