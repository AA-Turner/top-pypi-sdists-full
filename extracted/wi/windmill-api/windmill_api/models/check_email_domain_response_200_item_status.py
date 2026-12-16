from enum import Enum


class CheckEmailDomainResponse200ItemStatus(str, Enum):
    ERROR = "error"
    OK = "ok"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
