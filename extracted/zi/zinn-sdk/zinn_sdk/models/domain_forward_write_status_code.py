from enum import IntEnum


class DomainForwardWriteStatusCode(IntEnum):
    VALUE_301 = 301
    VALUE_302 = 302

    def __str__(self) -> str:
        return str(self.value)
