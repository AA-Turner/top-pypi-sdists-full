from enum import IntEnum


class ListPublicAgedDomainsPerPage(IntEnum):
    VALUE_24 = 24
    VALUE_48 = 48
    VALUE_96 = 96

    def __str__(self) -> str:
        return str(self.value)
