from enum import StrEnum


class AgedDomainOrderDestinationKind(StrEnum):
    CODE = "code"
    REGISTRAR = "registrar"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
