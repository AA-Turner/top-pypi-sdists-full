from enum import IntEnum


class DomainForwardReadingForwardType0StatusCode(IntEnum):
    VALUE_301 = 301
    VALUE_302 = 302

    def __str__(self) -> str:
        return str(self.value)
