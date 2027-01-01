from enum import StrEnum


class RelationCardinality(StrEnum):
    N1 = "n:1"
    NN = "n:n"
    VALUE_1 = "1:n"
    VALUE_3 = "1:1"

    def __str__(self) -> str:
        return str(self.value)
