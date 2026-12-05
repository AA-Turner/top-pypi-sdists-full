from enum import StrEnum


class ListPayPalLocalMethodsResponse200MethodsItem(StrEnum):
    BANCONTACT = "bancontact"
    BLIK = "blik"
    EPS = "eps"
    IDEAL = "ideal"
    P24 = "p24"

    def __str__(self) -> str:
        return str(self.value)
