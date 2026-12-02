from enum import StrEnum


class TaxTreatment(StrEnum):
    EXEMPT = "exempt"
    NOT_REGISTERED = "not_registered"
    OUTSIDE_SCOPE = "outside_scope"
    REVERSE_CHARGE = "reverse_charge"
    STANDARD = "standard"
    ZERO_RATED = "zero_rated"

    def __str__(self) -> str:
        return str(self.value)
